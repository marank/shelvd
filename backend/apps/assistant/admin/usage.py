from django.contrib import admin

from ..models import Usage


@admin.register(Usage)
class UsageAdmin(admin.ModelAdmin[Usage]):
    list_display = ["user", "day", "questions", "input_tokens", "output_tokens"]
    list_filter = ["day"]
