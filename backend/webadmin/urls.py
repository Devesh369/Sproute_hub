from django.urls import path
from webadmin import views

app_name = "webadmin"

urlpatterns = [
    path("login/", views.staff_login_view, name="login"),
    path("2fa/", views.staff_2fa_view, name="two_fa"),
    path("forgot-password/", views.forgot_password_view, name="forgot_password"),
    path("logout/", views.staff_logout_view, name="logout"),
    path("", views.dashboard_view, name="dashboard"),
    path("components/", views.components_demo_view, name="components"),
    path("users/", views.users_list_view, name="users"),
    path("menu/categories/", views.menu_categories_view, name="menu_categories"),
    path("menu/categories/reorder/", views.menu_categories_reorder_view, name="menu_categories_reorder"),
    path("settings/", views.settings_view, name="settings"),
    path("audit-logs/", views.audit_logs_view, name="audit_logs"),
    path("reservations/", views.placeholder_page_view, {"section": "reservations"}, name="reservations"),
    path("orders/", views.placeholder_page_view, {"section": "orders"}, name="orders"),
    path("events/", views.placeholder_page_view, {"section": "events"}, name="events"),
    path("crm/", views.placeholder_page_view, {"section": "crm"}, name="crm"),
]
