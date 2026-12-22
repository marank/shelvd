"""The language to answer in."""

from __future__ import annotations

from django.conf import settings
from django.utils.translation import get_language


def reader_language() -> str:
    """The request's language; the site's where translations are switched off."""
    return get_language() or settings.LANGUAGE_CODE
