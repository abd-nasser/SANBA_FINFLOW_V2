# directeur_app/urls.py
from django.urls import path
from . import views

app_name = "directeur_app"

urlpatterns = [
    path("", views.DGDashboardView.as_view(), name="dg_dashboard"),
]
