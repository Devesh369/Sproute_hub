from django.shortcuts import render
from apps.accounts.permissions import staff_module_required


@staff_module_required("app_admin")
def app_dashboard_view(request):
    return render(request, "appadmin/dashboard.html", {"page_title": "App Admin Overview"})


@staff_module_required("app_admin")
def app_section_view(request, section):
    titles = {
        "config": "Mobile App Config",
        "push": "Push Notifications",
        "flags": "Feature Flags",
    }
    return render(request, "appadmin/dashboard.html", {"page_title": titles.get(section, section.title())})
