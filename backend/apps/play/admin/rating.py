from django.contrib import admin

from ..models import PlayRating


@admin.register(PlayRating)
class PlayRatingAdmin(admin.ModelAdmin[PlayRating]):
    list_display = ["work", "user", "rating", "updated_at"]
    list_filter = ["rating"]
    raw_id_fields = ["work"]
