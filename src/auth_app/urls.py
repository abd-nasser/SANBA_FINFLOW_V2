# auth_app/urls.py
from django.urls import path
from . import views

app_name = "auth_app"

urlpatterns = [
    path("", views.login_erp_view, name="login"),
    path("logout/", views.logout_view, name="logout"),
    path("mon-compte/identifiants/", views.change_credentials_view, name="change_credentials"),
    path("personnel/create/", views.personnel_create_htmx, name="personnel_create"),
    path("personnel/<int:pk>/edit/", views.personnel_edit_htmx, name="personnel_edit"),
    path("personnel/<int:pk>/toggle/", views.personnel_toggle_active_htmx, name="personnel_toggle"),
]