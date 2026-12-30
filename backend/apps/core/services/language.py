"""The language to answer in, and texts that are kept once per language."""

from __future__ import annotations

import re

from django.conf import settings
from django.utils.translation import get_language
from django.utils.translation import gettext as _
from ninja.errors import HttpError


def reader_language() -> str:
    """The request's language; the site's where translations are switched off."""
    return get_language() or settings.LANGUAGE_CODE


# "de", "gsw", "pt-BR", "zh-Hant": what a text may be kept under.
CODE = re.compile(r"[a-z]{2,3}(-[a-z0-9]{2,8})*", re.IGNORECASE)


def _base(code: str) -> str:
    return code.split("-")[0].lower()


def description_for(texts: dict[str, str], language: str | None = None) -> tuple[str, str]:
    """(text, its language): the reader's language, else the site's, else any other. A
    regional one ("pt-BR") stands in for its language."""
    wanted = language or reader_language()
    order = [wanted, settings.LANGUAGE_CODE, *(code for code, _name in settings.LANGUAGES)]
    written = [code for code, text in texts.items() if text]
    for asked in order:
        close = [code for code in written if _base(code) == _base(asked)]
        if close:
            code = min(close, key=lambda code: (code.lower() != asked.lower(), "-" in code))
            return texts[code], code
    return (texts[written[0]], written[0]) if written else ("", "")


def _normal(code: str) -> str:
    """ "PT-br" → "pt-BR": one way to write a language, so it is there once."""
    if not CODE.fullmatch(code):
        raise HttpError(400, _("Unknown language: %(code)s") % {"code": code[:40]})
    language, *rest = code.split("-")
    parts = [p.upper() if len(p) == 2 else p.title() if len(p) == 4 else p.lower() for p in rest]
    return "-".join([language.lower(), *parts])


def merge_descriptions(current: dict[str, str], new: dict[str, str]) -> dict[str, str]:
    """`new` texts over `current` ones, by language – any language, not only the site's
    (400 for what is no language code); empty ones remove theirs."""
    merged = {**current, **{_normal(code): text.strip() for code, text in new.items()}}
    return {code: text for code, text in merged.items() if text}
