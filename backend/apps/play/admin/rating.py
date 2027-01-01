from django.contrib import admin

from ..models import WorkRating


@admin.register(WorkRating)
class WorkRatingAdmin(admin.ModelAdmin[WorkRating]):
    list_display = ["work", "user", "rating", "updated_at"]
    list_filter = ["rating"]
    raw_id_fields = ["work"]
