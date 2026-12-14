import json
import pyotp
import pytest
from django.core.cache import cache
from django.core.management import call_command
from apps.accounts.models import StaffProfile, User
from apps.core.models import AuditLog, SiteSettings
from apps.menu.models import Menu, MenuCategory, MenuItem


@pytest.fixture(autouse=True)
def clear_cache_between_tests():
    cache.clear()
    yield
    cache.clear()


@pytest.fixture
def seeded_db(db):
    call_command("seed_demo")


@pytest.mark.django_db
def test_public_pages_render(client, seeded_db):
    for path, expected in [
        ("/", "Sproute Hub"),
        ("/menu/", "Avocado"),
        ("/about/", "The 1954 Row House"),
        ("/gallery/", "Courtyard Morning Light"),
        ("/contact/", "Opening Hours"),
        ("/style-guide/", "Sproute Hub Design System"),
    ]:
        resp = client.get(path)
        assert resp.status_code == 200
        assert expected in resp.content.decode("utf-8")


@pytest.mark.django_db
def test_otp_rate_limit_wrong_and_expired(client, seeded_db):
    phone = "9876500001"
    # 3 allowed
    for _ in range(3):
        r = client.post("/api/auth/otp/send/", data=json.dumps({"phone": phone}), content_type="application/json")
        assert r.status_code == 200

    # 4th blocked
    r4 = client.post("/api/auth/otp/send/", data=json.dumps({"phone": phone}), content_type="application/json")
    assert r4.status_code == 429

    # Wrong OTP
    r_wrong = client.post(
        "/api/auth/otp/verify/",
        data=json.dumps({"phone": phone, "otp": "000000"}),
        content_type="application/json",
    )
    assert r_wrong.status_code == 400

    # Expired OTP
    cache.delete(f"otp_code:{phone}")
    r_exp = client.post(
        "/api/auth/otp/verify/",
        data=json.dumps({"phone": phone, "otp": "123456"}),
        content_type="application/json",
    )
    assert r_exp.status_code == 400

    # Valid OTP sets session cookie and shows name in header
    cache.set(f"otp_code:{phone}", "654321", timeout=300)
    r_ok = client.post(
        "/api/auth/otp/verify/",
        data=json.dumps({"phone": phone, "otp": "654321", "name": "Kiran Guest"}),
        content_type="application/json",
    )
    assert r_ok.status_code == 200
    assert "sessionid" in r_ok.cookies
    home = client.get("/")
    assert "Kiran Guest" in home.content.decode("utf-8")


@pytest.mark.django_db
def test_manager_2fa_lockout_and_logout(client, seeded_db):
    manager = User.objects.get(phone="9000000002")
    profile = manager.staff_profile

    # Login with password -> redirected to 2FA
    resp = client.post("/webadmin/login/", {"identifier": "manager@sproutecafe.com", "password": "Sproute@123"})
    assert resp.status_code == 302
    assert resp.url == "/webadmin/2fa/"

    # Cannot access dashboard before 2FA
    dash_blocked = client.get("/webadmin/")
    assert dash_blocked.status_code == 302
    assert dash_blocked.url == "/webadmin/2fa/"

    # Wrong 2FA code
    r_bad_2fa = client.post("/webadmin/2fa/", {"code": "000000"})
    assert r_bad_2fa.status_code == 400

    # Valid 2FA code
    valid_code = pyotp.TOTP(profile.totp_secret).now()
    r_good_2fa = client.post("/webadmin/2fa/", {"code": valid_code})
    assert r_good_2fa.status_code == 302
    assert r_good_2fa.url == "/webadmin/"

    # Logout works
    r_out = client.get("/webadmin/logout/")
    assert r_out.status_code == 302
    assert client.get("/webadmin/").status_code == 302

    # 5 wrong password attempts -> lockout
    for _ in range(5):
        r_fail = client.post("/webadmin/login/", {"identifier": "9000000002", "password": "wrong"})
    assert r_fail.status_code == 423


@pytest.mark.django_db
def test_staff_cannot_open_users_page_and_owner_crud_audits(client, seeded_db):
    # Staff login
    client.post("/webadmin/login/", {"identifier": "9000000003", "password": "Sproute@123"})
    assert client.get("/webadmin/users/").status_code == 403

    # Owner login + 2FA
    owner = User.objects.get(phone="9000000001")
    client.post("/webadmin/login/", {"identifier": "owner@sproutecafe.com", "password": "Sproute@123"})
    code = pyotp.TOTP(owner.staff_profile.totp_secret).now()
    client.post("/webadmin/2fa/", {"code": code})

    assert client.get("/webadmin/users/").status_code == 200
    assert client.get("/webadmin/components/").status_code == 200

    # Create user
    r_create = client.post(
        "/webadmin/users/",
        {"action": "create", "name": "New Chef", "email": "chef@sproutecafe.com", "phone": "9111122222", "role": "staff", "is_active": "on"},
    )
    assert r_create.status_code == 302
    created_user = User.objects.get(phone="9111122222")
    assert AuditLog.objects.filter(action="create", model="accounts.user", object_id=str(created_user.pk)).exists()

    # Update user
    client.post(
        "/webadmin/users/",
        {"action": "update", "user_id": created_user.pk, "name": "Head Chef", "email": "chef@sproutecafe.com", "phone": "9111122222", "role": "editor", "is_active": "on"},
    )
    created_user.refresh_from_db()
    assert created_user.name == "Head Chef"
    assert AuditLog.objects.filter(action="update", model="accounts.user", object_id=str(created_user.pk)).exists()

    # Delete (deactivate) user
    client.post("/webadmin/users/", {"action": "delete", "user_id": created_user.pk})
    created_user.refresh_from_db()
    assert not created_user.is_active
    assert AuditLog.objects.filter(action="delete", model="accounts.user", object_id=str(created_user.pk)).exists()


@pytest.mark.django_db
def test_menu_api_cache_and_invalidation(client, seeded_db):
    r1 = client.get("/api/menu/")
    assert r1.status_code == 200
    assert r1["X-Cache"] == "MISS"
    data = r1.json()
    assert len(data["menus"]) >= 2

    r2 = client.get("/api/menu/")
    assert r2.status_code == 200
    assert r2["X-Cache"] == "HIT"

    # Saving an item clears cache
    item = MenuItem.objects.first()
    item.price_paise += 1000
    item.save()

    r3 = client.get("/api/menu/")
    assert r3["X-Cache"] == "MISS"

    r_item = client.get(f"/api/menu/items/{item.slug}/")
    assert r_item.status_code == 200
    assert r_item.json()["slug"] == item.slug


@pytest.mark.django_db
def test_settings_update_reflects_in_public_api_and_footer_and_audit(client, seeded_db):
    owner = User.objects.get(phone="9000000001")
    client.post("/webadmin/login/", {"identifier": "owner@sproutecafe.com", "password": "Sproute@123"})
    client.post("/webadmin/2fa/", {"code": pyotp.TOTP(owner.staff_profile.totp_secret).now()})

    payload = {
        "action": "save_settings",
        "gst_percent": "5.00",
        "google_review_url": "https://g.page/r/sproutecafe/review",
        "whatsapp_template": "Hi {name}, ref {ref}",
        "sms_template": "Hi {name}, ref {ref}",
        "email_template": "Hi {name}, ref {ref}",
    }
    for day in ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]:
        payload[f"{day}_open"] = "07:00"
        payload[f"{day}_close"] = "23:00"

    r_save = client.post("/webadmin/settings/", payload)
    assert r_save.status_code == 302
    assert AuditLog.objects.filter(action="update", model="core.sitesettings").exists()

    pub = client.get("/api/settings/public/").json()
    assert pub["opening_hours"]["monday"]["open"] == "07:00"

    home = client.get("/").content.decode("utf-8")
    assert "07:00" in home
