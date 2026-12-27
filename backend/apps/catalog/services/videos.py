"""A game's videos: following what a source says, what admins set, and their stills."""

from __future__ import annotations

import httpx
from django.conf import settings
from django.db import transaction
from django.utils.translation import gettext as _
from ninja.errors import HttpError

from ..models import Work, WorkVideo
from ..models.work_video import MANUAL
from ..schemas import VideoIn

STILL_URL = "https://i.ytimg.com/vi/{youtube_id}/hqdefault.jpg"
STILL_MAX_BYTES = 1024 * 1024
NAME_LENGTH = 200


@transaction.atomic
def sync(work: Work, source: str, found: list[tuple[str, str]]) -> None:
    """The source's videos of the game are now exactly these (YouTube id, name). What an
    admin added or hid stays as it is."""
    present = {video.youtube_id: video for video in work.videos.all()}
    wanted = dict(found)
    for position, (youtube_id, name) in enumerate(wanted.items()):
        name = name[:NAME_LENGTH]
        video = present.get(youtube_id)
        if video is None:
            work.videos.create(youtube_id=youtube_id, name=name, source=source, position=position)
        elif video.source == source and (video.name, video.position) != (name, position):
            video.name, video.position = name, position
            video.save(update_fields=["name", "position", "updated_at"])
    gone = [
        video.pk
        for video in present.values()
        if video.source == source and not video.hidden and video.youtube_id not in wanted
    ]
    if gone:
        work.videos.filter(pk__in=gone).delete()


@transaction.atomic
def set_videos(work: Work, videos: list[VideoIn]) -> None:
    """All of the game's videos as the editor has them: new ones are an admin's own; one
    left out is removed – a source's is hidden instead, or it would come back."""
    present = {video.youtube_id: video for video in work.videos.all()}
    given = {video.youtube_id: video for video in videos}
    for position, data in enumerate(given.values()):
        video = present.get(data.youtube_id) or WorkVideo(
            work=work, youtube_id=data.youtube_id, source=MANUAL
        )
        if video.source == MANUAL:
            video.name, video.position = data.name.strip(), position
        video.hidden = data.hidden
        video.save()
    left_out = work.videos.exclude(youtube_id__in=given)
    left_out.filter(source=MANUAL).delete()
    left_out.update(hidden=True)


def take_over(source: Work, target: Work) -> None:
    """The videos of a game that is going away, as far as the target lacks them."""
    known = target.videos.values_list("youtube_id", flat=True)
    source.videos.exclude(youtube_id__in=list(known)).update(work=target)


def still(video: WorkVideo) -> bytes:
    """The video's still (JPEG) from YouTube: through the server, so that looking at a
    game's page tells YouTube nothing."""
    try:
        response = httpx.get(
            STILL_URL.format(youtube_id=video.youtube_id),
            timeout=settings.PROVIDER_TIMEOUT,
            follow_redirects=False,
        )
    except httpx.HTTPError as exc:
        raise HttpError(502, _("The source did not answer. Try again later.")) from exc
    content_type = response.headers.get("content-type", "").split(";")[0].strip()
    # A video that was taken down has none (404, with a grey picture).
    if (
        response.status_code != httpx.codes.OK
        or content_type != "image/jpeg"
        or len(response.content) > STILL_MAX_BYTES
    ):
        raise HttpError(404, _("There is no picture of this video."))
    return response.content
