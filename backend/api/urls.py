from django.urls import path
from api import views

app_name = "api"

urlpatterns = [
    path("health/", views.health_check, name="health"),
    path("auth/otp/send/", views.otp_send_view, name="otp_send"),
    path("auth/otp/verify/", views.otp_verify_view, name="otp_verify"),
    path("menu/", views.public_menu_view, name="public_menu"),
    path("menu/items/<slug:slug>/", views.public_menu_item_view, name="public_menu_item"),
    path("settings/public/", views.public_settings_view, name="public_settings"),
]
