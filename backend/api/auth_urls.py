from django.urls import path
from api import views

urlpatterns = [
    path("otp/send/", views.otp_send_view, name="auth_otp_send"),
    path("otp/verify/", views.otp_verify_view, name="auth_otp_verify"),
]
