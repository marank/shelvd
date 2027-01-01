from django.contrib import admin

from ..models import WishlistEntry


@admin.register(WishlistEntry)
class TrackingAdmin(admin.ModelAdmin[WishlistEntry]):
    list_display = ["release", "user", "status", "library", "ordered_on"]
    list_filter = ["status"]
    raw_id_fields = ["release"]
