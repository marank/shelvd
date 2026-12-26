from django.contrib import admin

from ..models import Draft


@admin.register(Draft)
class DraftAdmin(admin.ModelAdmin[Draft]):
    list_display = ["user", "library", "key", "created_at"]
    raw_id_fields = ["library"]
