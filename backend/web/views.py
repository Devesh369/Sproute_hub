from django.contrib.auth import logout
from django.shortcuts import redirect, render
from apps.content.models import GalleryItem, StorySection, TeamMember
from apps.core.models import Holiday, SiteSettings
from apps.menu.models import Menu


def home_view(request):
    menus = Menu.objects.filter(is_active=True).prefetch_related("categories__items")
    featured_items = []
    for m in menus:
        for c in m.categories.filter(is_active=True):
            featured_items.extend(list(c.items.filter(in_stock=True)[:3]))
    return render(request, "web/home.html", {"featured_items": featured_items[:6]})


def menu_page_view(request):
    menus = Menu.objects.filter(is_active=True).prefetch_related("categories__items__variants", "categories__items__addons")
    return render(request, "web/menu.html", {"menus": menus})


def about_view(request):
    stories = StorySection.objects.filter(is_active=True)
    team = TeamMember.objects.filter(is_active=True)
    return render(request, "web/about.html", {"stories": stories, "team": team})


def gallery_view(request):
    items = GalleryItem.objects.filter(is_active=True)
    return render(request, "web/gallery.html", {"items": items})


def contact_view(request):
    settings_obj = SiteSettings.get_solo()
    holidays = Holiday.objects.all()
    return render(request, "web/contact.html", {"settings_obj": settings_obj, "holidays": holidays})


def guest_login_view(request):
    if request.user.is_authenticated and request.user.role == "guest":
        return redirect("web:home")
    return render(request, "web/login.html")


def guest_logout_view(request):
    logout(request)
    return redirect("web:home")


def style_guide_view(request):
    sample_slots = ["09:00 AM", "10:30 AM", "12:00 PM", "01:30 PM", "06:30 PM", "08:00 PM"]
    sample_tags = ["vegan", "gf", "high-protein", "jain-option"]
    return render(
        request,
        "web/style_guide.html",
        {"sample_slots": sample_slots, "sample_tags": sample_tags},
    )
