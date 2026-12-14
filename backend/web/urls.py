from django.urls import path
from web import views

app_name = "web"

urlpatterns = [
    path("", views.home_view, name="home"),
    path("menu/", views.menu_page_view, name="menu"),
    path("about/", views.about_view, name="about"),
    path("gallery/", views.gallery_view, name="gallery"),
    path("contact/", views.contact_view, name="contact"),
    path("login/", views.guest_login_view, name="login"),
    path("logout/", views.guest_logout_view, name="logout"),
    path("style-guide/", views.style_guide_view, name="style_guide"),
]
