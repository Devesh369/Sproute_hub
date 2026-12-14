from django.urls import path
from appadmin import views

app_name = "appadmin"

urlpatterns = [
    path("", views.app_dashboard_view, name="dashboard"),
    path("config/", views.app_section_view, {"section": "config"}, name="config"),
    path("push/", views.app_section_view, {"section": "push"}, name="push"),
    path("flags/", views.app_section_view, {"section": "flags"}, name="flags"),
]
