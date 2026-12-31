"""A game once more, as the start of one much like it (a remake, a collection)."""

from __future__ import annotations

from django.db import transaction
from django.utils.translation import gettext as _

from apps.accounts.models import User

from ..models import Release, Work
from .review import stamp

WORK_FIELDS = (
    "media_type",
    "summaries",
    "remarks",
    "first_release_date",
    "first_release_precision",
    "game_modes",
    "perspectives",
    "languages",
)
RELEASE_FIELDS = (
    "platform",
    "region",
    "title",
    "edition",
    "age_rating",
    "summaries",
    "remarks",
    "release_number",
    "players_offline",
    "players_online",
    "release_date",
    "release_precision",
    "publisher",
)


@transaction.atomic
def duplicate_work(work: Work, user: User) -> Work:
    """The game with its releases, but nothing that is this one's alone: covers, barcodes
    and product codes, trailers, facts and the link to its sources. No copies either."""
    title = _("%(title)s (copy)") % {"title": work.title[:280]}
    copy = Work(title=title, **{name: getattr(work, name) for name in WORK_FIELDS})
    stamp(copy, user)
    copy.save()
    for terms in ("genres", "developers", "series", "franchises"):
        getattr(copy, terms).set(getattr(work, terms).all())
    for release in work.releases.order_by("sort_date", "pk"):
        twin = Release(work=copy, **{name: getattr(release, name) for name in RELEASE_FIELDS})
        stamp(twin, user)
        twin.save()
        twin.developers.set(release.developers.all())
    return copy
