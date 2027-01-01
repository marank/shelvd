from django.contrib import admin

from ..models import Release, Work, WorkPart, WorkVideo


class ReleaseInline(admin.TabularInline[Release, Work]):
    model = Release
    extra = 0
    fields = ["platform", "region", "title", "edition", "release_date", "publisher"]
    autocomplete_fields = ["publisher"]


class VideoInline(admin.TabularInline[WorkVideo, Work]):
    model = WorkVideo
    extra = 0
    fields = ["youtube_id", "name", "source", "hidden", "position"]


class PartInline(admin.TabularInline[WorkPart, Work]):
    model = WorkPart
    fk_name = "collection"
    extra = 0
    fields = ["part", "position"]
    autocomplete_fields = ["part"]


@admin.register(Work)
class WorkAdmin(admin.ModelAdmin[Work]):
    list_display = ["title", "media_type", "first_release_date", "first_release_precision"]
    list_filter = ["media_type", "genres"]
    search_fields = ["title"]
    filter_horizontal = ["genres", "developers"]
    inlines = [ReleaseInline, PartInline, VideoInline]
    autocomplete_fields = ["based_on"]
