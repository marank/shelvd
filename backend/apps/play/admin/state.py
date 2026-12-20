from django.contrib import admin

from ..models import PlayState


@admin.register(PlayState)
class PlayStateAdmin(admin.ModelAdmin[PlayState]):
    list_display = ["work", "platform", "user", "status", "completed", "finished_on", "manual"]
    list_filter = ["status", "manual"]
    raw_id_fields = ["work"]
