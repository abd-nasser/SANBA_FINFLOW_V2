# client_app/admin.py
from django.contrib import admin
from .models import Client


@admin.register(Client)
class ClientAdmin(admin.ModelAdmin):
    list_display = ("nom", "type_client", "telephone", "email", "has_portal", "created_by", "created_at")
    list_filter = ("type_client", "created_at")
    search_fields = ("nom", "telephone", "email", "user__username")
    raw_id_fields = ("user", "created_by")
