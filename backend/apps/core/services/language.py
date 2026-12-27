"""The language to answer in, and texts that are kept once per language."""

from __future__ import annotations

from django.conf import settings
from django.utils.translation import get_language
from django.utils.translation import gettext as _
from ninja.errors import HttpError


def reader_language() -> str:
    """The request's language; the site's where translations are switched off."""
    return get_language() or settings.LANGUAGE_CODE


def description_for(texts: dict[str, str], language: str | None = None) -> tuple[str, str]:
    """(text, its language): the reader's language, else the site's, else any other."""
    wanted = (language or reader_language()).split("-")[0]
    order = [wanted, settings.LANGUAGE_CODE, *(code for code, _name in settings.LANGUAGES)]
    for code in [*order, *texts]:
        if texts.get(code):
            return texts[code], code
    return "", ""


def merge_descriptions(current: dict[str, str], new: dict[str, str]) -> dict[str, str]:
    """`new` texts over `current` ones, by language; empty ones remove theirs. Only the
    site's languages (400 otherwise)."""
    languages = {code for code, _name in settings.LANGUAGES}
    if unknown := set(new) - languages:
        raise HttpError(400, _("Unknown language: %(code)s") % {"code": ", ".join(sorted(unknown))})
    merged = {**current, **{code: text.strip() for code, text in new.items()}}
    return {code: text for code, text in merged.items() if text}
