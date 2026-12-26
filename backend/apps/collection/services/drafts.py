"""Games collected while adding, kept until they are saved or removed."""

import json
from typing import Any
from uuid import UUID

from django.utils.translation import gettext as _
from ninja.errors import HttpError

from apps.accounts.models import User

from ..models import Draft
from .access import get_library

MAX_DRAFTS = 1000
MAX_SIZE = 20_000


def keep(user: User, key: str, library_id: UUID | None, payload: dict[str, Any]) -> Draft:
    if len(key) > 64 or len(json.dumps(payload)) > MAX_SIZE:
        raise HttpError(400, _("That is too much to keep."))
    library = get_library(user, library_id) if library_id else None
    known = Draft.objects.filter(user=user, key=key).exists()
    if not known and Draft.objects.filter(user=user).count() >= MAX_DRAFTS:
        raise HttpError(400, _("The list of new arrivals is full. Save it first."))
    draft, _created = Draft.objects.update_or_create(
        user=user, key=key, defaults={"library": library, "payload": payload}
    )
    return draft
