from django.urls import path

from . import views


urlpatterns = [
    path("", views.admin_auth_hub, name="admin_home_view"),
    path("", views.admin_auth_hub, name="admin_signup"),
]
