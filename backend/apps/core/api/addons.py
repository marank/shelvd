"""Add-on packages: which ones this server runs, and their frontend files."""

from __future__ import annotations

import mimetypes

from django.http import FileResponse, HttpRequest, HttpResponse
from django.http.response import HttpResponseBase
from django.utils.translation import gettext as _
from ninja import Router, Schema
from ninja.errors import HttpError

from ..selectors import AddonInfo, addon_packages, internal_url, web_file

router = Router(tags=["addons"])

# Browsers run a module only with a JavaScript type; don't leave it to the system's table.
TYPES = {".js": "text/javascript", ".css": "text/css", ".json": "application/json"}
# Their names never change; everything else carries a hash in its name.
ENTRY_FILES = {"index.js", "style.css"}


class AddonOut(Schema):
    name: str
    version: str
    kit: int | None
    requires: str
    loaded: bool
    problem: str
    entry: str | None
    styles: str | None


@router.get("", response=list[AddonOut])
def list_addons(request: HttpRequest) -> list[AddonInfo]:
    return addon_packages()


@router.get("/{name}/web/{path:path}", include_in_schema=False)
def addon_file(request: HttpRequest, name: str, path: str) -> HttpResponseBase:
    """Only for signed-in users, so a server doesn't tell strangers which add-ons it runs."""
    target = web_file(name, path)
    if target is None:
        raise HttpError(404, _("Add-on file not found."))
    content_type = TYPES.get(target.suffix) or mimetypes.guess_type(target.name)[0]
    content_type = content_type or "application/octet-stream"
    response: HttpResponseBase
    handed_over = internal_url(target)
    if handed_over:
        response = HttpResponse(content_type=content_type)
        response["X-Accel-Redirect"] = handed_over
    else:
        response = FileResponse(target.open("rb"), content_type=content_type)
    response["Cache-Control"] = (
        "private, no-cache" if path in ENTRY_FILES else "private, max-age=31536000, immutable"
    )
    return response
