import json
from django.contrib.auth import login
from django.core.cache import cache
from django.db import connection
from django.http import JsonResponse
from django.shortcuts import get_object_or_404
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_GET, require_POST
from apps.accounts.models import User, normalize_phone
from apps.accounts.services import send_guest_otp, verify_guest_otp
from apps.core.models import Holiday, SiteSettings
from apps.menu.models import MENU_CACHE_KEY, MENU_ITEM_CACHE_PREFIX, Menu, MenuItem


def _parse_json_body(request):
    if request.content_type and "application/json" in request.content_type:
        try:
            return json.loads(request.body.decode("utf-8") or "{}")
        except json.JSONDecodeError:
            return {}
    return request.POST


@require_GET
def health_check(request):
    with connection.cursor() as cursor:
        cursor.execute("SELECT 1")
    return JsonResponse({"status": "ok", "service": "Sproute Hub"})


@csrf_exempt
@require_POST
def otp_send_view(request):
    data = _parse_json_body(request)
    phone = data.get("phone", "")
    ok, message, _otp = send_guest_otp(phone)
    status_code = 200 if ok else (429 if "Too many" in message else 400)
    return JsonResponse({"ok": ok, "message": message}, status=status_code)


@csrf_exempt
@require_POST
def otp_verify_view(request):
    data = _parse_json_body(request)
    phone = data.get("phone", "")
    otp = data.get("otp", "")
    name = (data.get("name") or "").strip()

    ok, message = verify_guest_otp(phone, otp)
    if not ok:
        return JsonResponse({"ok": False, "message": message}, status=400)

    norm_phone = normalize_phone(phone)
    user, created = User.objects.get_or_create(
        phone=norm_phone,
        defaults={"name": name or f"Guest {norm_phone[-4:]}", "role": User.ROLE_GUEST},
    )
    if not created and name and not user.name:
        user.name = name
        user.save(update_fields=["name"])

    login(request, user, backend="django.contrib.auth.backends.ModelBackend")
    return JsonResponse(
        {
            "ok": True,
            "message": "Signed in successfully.",
            "user": {
                "id": user.pk,
                "phone": user.phone,
                "name": user.name,
                "role": user.role,
            },
        }
    )


def _serialize_item(item: MenuItem) -> dict:
    return {
        "id": item.pk,
        "name": item.name,
        "name_gu": item.name_gu,
        "name_hi": item.name_hi,
        "slug": item.slug,
        "description": item.description,
        "price_paise": item.price_paise,
        "price_rupees": item.price_rupees,
        "tags": item.tags,
        "prep_minutes": item.prep_minutes,
        "in_stock": item.in_stock,
        "image_url": item.image_url,
        "variants": [
            {
                "id": v.pk,
                "name": v.name,
                "price_delta_paise": v.price_delta_paise,
                "is_default": v.is_default,
            }
            for v in item.variants.all()
        ],
        "addons": [
            {
                "id": a.pk,
                "name": a.name,
                "price_paise": a.price_paise,
                "is_available": a.is_available,
            }
            for a in item.addons.filter(is_available=True)
        ],
    }


@require_GET
def public_menu_view(request):
    cached = cache.get(MENU_CACHE_KEY)
    if cached is not None:
        resp = JsonResponse(cached)
        resp["X-Cache"] = "HIT"
        return resp

    menus = Menu.objects.filter(is_active=True).prefetch_related(
        "categories__items__variants",
        "categories__items__addons",
    )
    payload = {
        "menus": [
            {
                "id": m.pk,
                "name": m.name,
                "slug": m.slug,
                "categories": [
                    {
                        "id": c.pk,
                        "name": c.name,
                        "slug": c.slug,
                        "available_for_pickup": c.available_for_pickup,
                        "image_url": c.display_image,
                        "items": [_serialize_item(it) for it in c.items.all()],
                    }
                    for c in m.categories.filter(is_active=True)
                ],
            }
            for m in menus
        ]
    }
    cache.set(MENU_CACHE_KEY, payload, timeout=300)
    resp = JsonResponse(payload)
    resp["X-Cache"] = "MISS"
    return resp


@require_GET
def public_menu_item_view(request, slug):
    cache_key = f"{MENU_ITEM_CACHE_PREFIX}{slug}"
    cached = cache.get(cache_key)
    if cached is not None:
        resp = JsonResponse(cached)
        resp["X-Cache"] = "HIT"
        return resp

    item = get_object_or_404(
        MenuItem.objects.prefetch_related("variants", "addons"),
        slug=slug,
    )
    payload = _serialize_item(item)
    cache.set(cache_key, payload, timeout=300)
    resp = JsonResponse(payload)
    resp["X-Cache"] = "MISS"
    return resp


@require_GET
def public_settings_view(request):
    s = SiteSettings.get_solo()
    holidays = list(Holiday.objects.values("date", "reason"))
    return JsonResponse(
        {
            "cafe_name": s.cafe_name,
            "tagline": s.tagline,
            "opening_hours": s.opening_hours,
            "holidays": holidays,
            "address": s.address,
            "phone": s.phone,
            "whatsapp_number": s.whatsapp_number,
            "email": s.email,
            "google_maps_url": s.google_maps_url,
            "google_review_url": s.google_review_url,
            "fssai_number": s.fssai_number,
            "social_links": s.social_links,
            "gst_percent": str(s.gst_percent),
        }
    )
