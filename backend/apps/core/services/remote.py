"""A picture from an address somebody pasted (a cover seen in a shop).

The address is anybody's, so the request must not reach anything but the public
internet: https only, on the standard port, to a host whose every address is public –
and the connection goes to the address that was checked, not to the name again (a name
may answer differently the second time). Redirects are followed a few times, each checked
the same way; nothing larger than the limit is read."""

from __future__ import annotations

import ipaddress
import logging
import socket
from io import BytesIO
from urllib.parse import SplitResult, urljoin, urlsplit

import httpx
from django.conf import settings
from django.core.files.uploadedfile import SimpleUploadedFile
from django.utils.translation import gettext as _
from ninja.errors import HttpError
from PIL import Image, UnidentifiedImageError

from .images import trim_border

logger = logging.getLogger(__name__)
MAX_REDIRECTS = 3
REDIRECTS = {301, 302, 303, 307, 308}
FORMATS = {
    "JPEG": ("jpg", "image/jpeg"),
    "PNG": ("png", "image/png"),
    "WEBP": ("webp", "image/webp"),
}


def _parts(url: str) -> SplitResult:
    parts = urlsplit(url.strip())
    try:
        port = parts.port
    except ValueError:
        port = -1
    if (
        parts.scheme != "https"
        or not parts.hostname
        or parts.username is not None
        or parts.password is not None
        or port not in (None, 443)
    ):
        raise HttpError(400, _("Enter the address of a picture, starting with https://."))
    return parts


def _address(host: str) -> str:
    """One address of the host – after making sure all of them are public ones."""
    try:
        infos = socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM)
    except OSError as exc:
        raise HttpError(400, _("This address can't be reached.")) from exc
    found = list(dict.fromkeys(str(info[4][0]).split("%")[0] for info in infos))
    if not found or not all(ipaddress.ip_address(address).is_global for address in found):
        raise HttpError(400, _("This address isn't allowed."))
    return found[0]


def _get(parts: SplitResult, address: str, max_bytes: int) -> tuple[int, str, bytes]:
    """(status, Location, body) of the address' answer, asked at `address`; the name is
    still what the certificate is checked against."""
    host = parts.hostname or ""
    literal = f"[{address}]" if ":" in address else address
    target = f"https://{literal}{parts.path or '/'}" + (f"?{parts.query}" if parts.query else "")
    with (
        httpx.Client(timeout=settings.PROVIDER_TIMEOUT, follow_redirects=False) as client,
        client.stream(
            "GET",
            target,
            headers={"Host": host, "User-Agent": "shelvd", "Accept": "image/*"},
            extensions={"sni_hostname": host},
        ) as response,
    ):
        body = b""
        if response.status_code == httpx.codes.OK:
            for chunk in response.iter_bytes():
                body += chunk
                if len(body) > max_bytes:
                    raise HttpError(400, _("The image is too large."))
        return response.status_code, response.headers.get("location", ""), body


def fetch(url: str, max_bytes: int) -> bytes:
    """What the address serves, at most `max_bytes` of it."""
    for _hop in range(MAX_REDIRECTS + 1):
        parts = _parts(url)
        address = _address(parts.hostname or "")
        try:
            status, location, body = _get(parts, address, max_bytes)
        except httpx.HTTPError as exc:
            logger.warning("Picture fetch failed: %s", type(exc).__name__)
            raise HttpError(502, _("The picture couldn't be loaded.")) from exc
        if status in REDIRECTS and location:
            url = urljoin(url, location)
            continue
        if status != httpx.codes.OK:
            raise HttpError(
                502, _("The picture couldn't be loaded (HTTP %(status)s).") % {"status": status}
            )
        return body
    raise HttpError(502, _("The picture couldn't be loaded."))


def cover_from(url: str, max_mb: int, trim: bool = True) -> SimpleUploadedFile:
    """The picture at `url` as an upload for a cover field; with `trim` without the plain
    border around it (a product photo on white becomes just the box)."""
    data = fetch(url, max_mb * 1024 * 1024)
    if trim:
        data = trim_border(data)
    try:
        with Image.open(BytesIO(data)) as image:
            extension, content_type = FORMATS[image.format or ""]
    except (UnidentifiedImageError, OSError, KeyError, Image.DecompressionBombError) as exc:
        raise HttpError(400, _("Only JPEG, PNG and WebP images are supported.")) from exc
    return SimpleUploadedFile(f"cover.{extension}", data, content_type=content_type)
