from django.contrib import admin

from ..models import Connection


@admin.register(Connection)
class ConnectionAdmin(admin.ModelAdmin[Connection]):
    list_display = ["application", "user", "created_at", "last_used_at"]
    readonly_fields = ["last_used_at"]
