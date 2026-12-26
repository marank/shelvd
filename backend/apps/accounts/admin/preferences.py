from django.contrib import admin

from ..models import Preferences


@admin.register(Preferences)
class PreferencesAdmin(admin.ModelAdmin[Preferences]):
    list_display = ["user", "updated_at"]
