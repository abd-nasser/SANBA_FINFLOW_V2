# client_app/urls.py
from django.urls import path
from . import views

app_name = "client_app"

urlpatterns = [
    path("", views.ClientListView.as_view(), name="client_list"),
    path("create/", views.ClientCreateHTMXView.as_view(), name="client_create"),
    path("<int:pk>/edit/", views.ClientEditHTMXView.as_view(), name="client_edit"),
    path(
        "<int:pk>/activate-portal/",
        views.ClientActivatePortalHTMXView.as_view(),
        name="client_activate_portal",
    ),
    path("portail/", views.ClientDashboardView.as_view(), name="client_dashboard"),
]
