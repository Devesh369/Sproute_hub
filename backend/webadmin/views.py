import csv
import json
from decimal import Decimal
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.core.paginator import Paginator
from django.db.models import Q
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST
from apps.accounts.models import StaffProfile, User, normalize_phone
from apps.accounts.permissions import staff_module_required
from apps.core.middleware import record_audit_event, serialize_instance
from apps.core.models import AuditLog, Holiday, SiteSettings
from apps.menu.models import Menu, MenuCategory


def staff_login_view(request):
    if request.method == "GET" and request.user.is_authenticated and request.user.role in User.STAFF_ROLES:
        if request.user.requires_2fa and not request.session.get("2fa_verified"):
            return redirect("webadmin:two_fa")
        return redirect("webadmin:dashboard")

    if request.method == "POST":
        identifier = (request.POST.get("identifier") or "").strip()
        password = request.POST.get("password") or ""

        user_obj = None
        if "@" in identifier:
            user_obj = User.objects.filter(email__iexact=identifier).first()
        else:
            user_obj = User.objects.filter(phone=normalize_phone(identifier)).first()

        if user_obj is None:
            messages.error(request, "Invalid credentials.")
            return render(request, "webadmin/login.html")

        profile, _ = StaffProfile.objects.get_or_create(
            user=user_obj, defaults={"totp_enabled": user_obj.requires_2fa}
        )
        if profile.is_locked():
            messages.error(request, "Account locked after 5 failed attempts. Please try again later.")
            return render(request, "webadmin/login.html", status=423)

        authed = authenticate(request, username=user_obj.phone, password=password)
        if authed is None or not authed.is_active or authed.role not in User.STAFF_ROLES:
            profile.record_failure()
            if profile.is_locked():
                messages.error(request, "Account locked after 5 failed attempts.")
                return render(request, "webadmin/login.html", status=423)
            messages.error(request, "Invalid email/phone or password.")
            return render(request, "webadmin/login.html", status=401)

        profile.reset_failures()
        login(request, authed)
        if authed.requires_2fa:
            request.session["2fa_verified"] = False
            return redirect("webadmin:two_fa")
        request.session["2fa_verified"] = True
        return redirect("webadmin:dashboard")

    return render(request, "webadmin/login.html")


def staff_2fa_view(request):
    if not request.user.is_authenticated or request.user.role not in User.STAFF_ROLES:
        return redirect("webadmin:login")

    profile, _ = StaffProfile.objects.get_or_create(
        user=request.user, defaults={"totp_enabled": request.user.requires_2fa}
    )

    if request.method == "POST":
        if profile.is_locked():
            messages.error(request, "Account locked after 5 failed attempts.")
            return render(request, "webadmin/two_fa.html", status=423)

        code = request.POST.get("code", "")
        if profile.verify_totp(code):
            profile.reset_failures()
            request.session["2fa_verified"] = True
            return redirect("webadmin:dashboard")

        profile.record_failure()
        messages.error(request, "Invalid 6-digit authenticator code.")
        return render(request, "webadmin/two_fa.html", status=400)

    return render(request, "webadmin/two_fa.html")


def forgot_password_view(request):
    if request.method == "POST":
        email = (request.POST.get("email") or "").strip()
        messages.success(request, f"If {email} matches a staff account, a reset link has been sent.")
        return redirect("webadmin:login")
    return render(request, "webadmin/forgot_password.html")


def staff_logout_view(request):
    request.session.pop("2fa_verified", None)
    logout(request)
    return redirect("webadmin:login")


@staff_module_required("dashboard")
def dashboard_view(request):
    return render(
        request,
        "webadmin/dashboard.html",
        {
            "user_count": User.objects.count(),
            "category_count": MenuCategory.objects.count(),
            "audit_count": AuditLog.objects.count(),
        },
    )


@staff_module_required("dashboard")
def components_demo_view(request):
    sample_rows = [
        {"id": 1, "name": "Avocado Bowl", "category": "Nourish Bowls", "status": "Active"},
        {"id": 2, "name": "Jaggery Oat Latte", "category": "Specialty Coffee", "status": "Pending"},
    ]
    return render(request, "webadmin/components_demo.html", {"sample_rows": sample_rows})


@staff_module_required("dashboard")
def placeholder_page_view(request, section):
    titles = {
        "reservations": "Reservations",
        "orders": "Pickup Orders",
        "events": "Events & Workshops",
        "crm": "Guest CRM",
    }
    return render(request, "webadmin/placeholder.html", {"page_title": titles.get(section, section.title())})


@staff_module_required("users")
def users_list_view(request):
    search = (request.GET.get("q") or "").strip()
    role_filter = (request.GET.get("role") or "").strip()
    qs = User.objects.all()
    if search:
        qs = qs.filter(Q(name__icontains=search) | Q(phone__icontains=search) | Q(email__icontains=search))
    if role_filter:
        qs = qs.filter(role=role_filter)

    if request.GET.get("export") == "csv":
        resp = HttpResponse(content_type="text/csv")
        resp["Content-Disposition"] = 'attachment; filename="users.csv"'
        writer = csv.writer(resp)
        writer.writerow(["ID", "Name", "Phone", "Email", "Role", "Active"])
        for u in qs:
            writer.writerow([u.pk, u.name, u.phone, u.email or "", u.role, u.is_active])
        return resp

    if request.method == "POST":
        action = request.POST.get("action", "create")
        if action in ("create", "update"):
            user_id = request.POST.get("user_id")
            name = (request.POST.get("name") or "").strip()
            email = (request.POST.get("email") or "").strip() or None
            phone = normalize_phone(request.POST.get("phone") or "")
            role = request.POST.get("role") or User.ROLE_STAFF
            is_active = request.POST.get("is_active") in ("on", "true", "1", "True")

            if user_id:
                obj = get_object_or_404(User, pk=user_id)
                before = serialize_instance(obj)
                obj.name = name
                obj.email = email
                obj.phone = phone
                obj.role = role
                obj.is_active = is_active
                obj.save()
                record_audit_event(AuditLog.ACTION_UPDATE, obj, before_json=before, after_json=serialize_instance(obj))
                messages.success(request, f"Updated user {obj.name or obj.phone}.")
            else:
                obj = User.objects.create_user(
                    phone=phone,
                    password=request.POST.get("password") or "Sproute@123",
                    name=name,
                    email=email,
                    role=role,
                    is_active=is_active,
                )
                StaffProfile.objects.get_or_create(user=obj, defaults={"totp_enabled": obj.requires_2fa})
                record_audit_event(AuditLog.ACTION_CREATE, obj, before_json=None, after_json=serialize_instance(obj))
                messages.success(request, f"Created user {obj.name or obj.phone}.")
            return redirect("webadmin:users")

        if action == "delete":
            obj = get_object_or_404(User, pk=request.POST.get("user_id"))
            before = serialize_instance(obj)
            obj.is_active = False
            obj.save(update_fields=["is_active"])
            record_audit_event(AuditLog.ACTION_DELETE, obj, before_json=before, after_json=serialize_instance(obj))
            messages.success(request, f"Deactivated user {obj.name or obj.phone}.")
            return redirect("webadmin:users")

    edit_user = None
    if request.GET.get("edit"):
        edit_user = User.objects.filter(pk=request.GET.get("edit")).first()

    paginator = Paginator(qs, 10)
    page_obj = paginator.get_page(request.GET.get("page"))

    return render(
        request,
        "webadmin/users.html",
        {
            "page_obj": page_obj,
            "search": search,
            "role_filter": role_filter,
            "roles": User.ROLE_CHOICES,
            "edit_user": edit_user,
        },
    )


@staff_module_required("menu")
def menu_categories_view(request):
    search = (request.GET.get("q") or "").strip()
    qs = MenuCategory.objects.select_related("menu").all()
    if search:
        qs = qs.filter(Q(name__icontains=search) | Q(menu__name__icontains=search))

    if request.method == "POST":
        action = request.POST.get("action", "create")
        if action in ("create", "update"):
            cat_id = request.POST.get("category_id")
            menu = get_object_or_404(Menu, pk=request.POST.get("menu_id"))
            name = (request.POST.get("name") or "").strip()
            sort_order = int(request.POST.get("sort_order") or 0)
            available_for_pickup = request.POST.get("available_for_pickup") in ("on", "true", "1", "True")
            image_file = request.FILES.get("image")

            if cat_id:
                cat = get_object_or_404(MenuCategory, pk=cat_id)
                before = serialize_instance(cat)
                cat.menu = menu
                cat.name = name
                cat.sort_order = sort_order
                cat.available_for_pickup = available_for_pickup
                if image_file:
                    cat.image = image_file
                cat.save()
                record_audit_event(AuditLog.ACTION_UPDATE, cat, before_json=before, after_json=serialize_instance(cat))
                messages.success(request, f"Updated category '{cat.name}'.")
            else:
                cat = MenuCategory.objects.create(
                    menu=menu,
                    name=name,
                    sort_order=sort_order,
                    available_for_pickup=available_for_pickup,
                    image=image_file,
                )
                record_audit_event(AuditLog.ACTION_CREATE, cat, before_json=None, after_json=serialize_instance(cat))
                messages.success(request, f"Created category '{cat.name}'.")
            return redirect("webadmin:menu_categories")

        if action == "delete":
            cat = get_object_or_404(MenuCategory, pk=request.POST.get("category_id"))
            if cat.items.exists():
                messages.error(request, f"Cannot delete '{cat.name}' because menu items exist in it.")
                return redirect("webadmin:menu_categories")
            before = serialize_instance(cat)
            cat_id_val = cat.pk
            cat_name = cat.name
            cat.delete()
            cat.pk = cat_id_val
            record_audit_event(AuditLog.ACTION_DELETE, cat, before_json=before, after_json=None)
            messages.success(request, f"Deleted category '{cat_name}'.")
            return redirect("webadmin:menu_categories")

    edit_cat = None
    if request.GET.get("edit"):
        edit_cat = MenuCategory.objects.filter(pk=request.GET.get("edit")).first()

    return render(
        request,
        "webadmin/menu_categories.html",
        {
            "categories": qs,
            "menus": Menu.objects.all(),
            "search": search,
            "edit_cat": edit_cat,
        },
    )


@staff_module_required("menu")
@require_POST
def menu_categories_reorder_view(request):
    try:
        payload = json.loads(request.body.decode("utf-8") or "{}")
        order_ids = payload.get("order", [])
    except json.JSONDecodeError:
        return JsonResponse({"ok": False}, status=400)

    for idx, cid in enumerate(order_ids, start=1):
        MenuCategory.objects.filter(pk=cid).update(sort_order=idx)
    return JsonResponse({"ok": True})


@staff_module_required("settings")
def settings_view(request):
    settings_obj = SiteSettings.get_solo()

    if request.method == "POST":
        action = request.POST.get("action", "save_settings")
        if action == "add_holiday":
            h_date = request.POST.get("holiday_date")
            h_reason = (request.POST.get("holiday_reason") or "").strip()
            if h_date and h_reason:
                hol, created = Holiday.objects.get_or_create(date=h_date, defaults={"reason": h_reason})
                if created:
                    record_audit_event(AuditLog.ACTION_CREATE, hol, before_json=None, after_json=serialize_instance(hol))
                messages.success(request, "Holiday added.")
            return redirect("webadmin:settings")

        if action == "remove_holiday":
            hol = get_object_or_404(Holiday, pk=request.POST.get("holiday_id"))
            before = serialize_instance(hol)
            hol_pk = hol.pk
            hol.delete()
            hol.pk = hol_pk
            record_audit_event(AuditLog.ACTION_DELETE, hol, before_json=before, after_json=None)
            messages.success(request, "Holiday removed.")
            return redirect("webadmin:settings")

        before = serialize_instance(settings_obj)
        hours = {}
        for day in ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]:
            hours[day] = {
                "open": request.POST.get(f"{day}_open", "08:30"),
                "close": request.POST.get(f"{day}_close", "22:30"),
                "closed": request.POST.get(f"{day}_closed") in ("on", "true", "1"),
            }
        settings_obj.opening_hours = hours
        settings_obj.gst_percent = Decimal(request.POST.get("gst_percent") or "5.00")
        settings_obj.google_review_url = (request.POST.get("google_review_url") or "").strip()
        settings_obj.whatsapp_template = request.POST.get("whatsapp_template") or settings_obj.whatsapp_template
        settings_obj.sms_template = request.POST.get("sms_template") or settings_obj.sms_template
        settings_obj.email_template = request.POST.get("email_template") or settings_obj.email_template
        settings_obj.save()

        record_audit_event(
            AuditLog.ACTION_UPDATE,
            settings_obj,
            before_json=before,
            after_json=serialize_instance(settings_obj),
        )
        messages.success(request, "Settings saved successfully.")
        return redirect("webadmin:settings")

    return render(
        request,
        "webadmin/settings.html",
        {
            "settings_obj": settings_obj,
            "holidays": Holiday.objects.all(),
        },
    )


@staff_module_required("audit_logs")
def audit_logs_view(request):
    action_filter = (request.GET.get("action") or "").strip()
    model_filter = (request.GET.get("model") or "").strip()
    qs = AuditLog.objects.select_related("actor").all()
    if action_filter:
        qs = qs.filter(action=action_filter)
    if model_filter:
        qs = qs.filter(model__icontains=model_filter)

    paginator = Paginator(qs, 20)
    page_obj = paginator.get_page(request.GET.get("page"))
    return render(
        request,
        "webadmin/audit_logs.html",
        {
            "page_obj": page_obj,
            "action_filter": action_filter,
            "model_filter": model_filter,
        },
    )
