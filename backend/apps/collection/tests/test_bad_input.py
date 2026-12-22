"""Input the app can't take is a bad request, never a server error."""

import struct
import zlib
from typing import Any

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import DataError

from apps.collection.models import Item, Library


def _huge_png() -> bytes:
    """A few bytes that claim 50000 × 50000 pixels."""

    def chunk(kind: bytes, data: bytes) -> bytes:
        body = kind + data
        return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body))

    header = struct.pack(">IIBBBBB", 50000, 50000, 8, 2, 0, 0, 0)
    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", header)
        + chunk(b"IDAT", zlib.compress(b"\x00" * 64))
        + chunk(b"IEND", b"")
    )


def test_a_picture_of_too_many_pixels_is_refused_not_an_error(
    api: Any, library: Library, stocked: dict[str, Item]
) -> None:
    upload = SimpleUploadedFile("cover.png", _huge_png(), content_type="image/png")
    path = f"/api/libraries/{library.pk}/items/{stocked['zelda'].pk}/cover"
    assert api.client.post(path, {"file": upload}).status_code == 400


def test_what_the_database_cannot_take_is_a_bad_request(
    api: Any, library: Library, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Postgres refuses a NUL character in a text (SQLite doesn't, hence the stand-in)."""

    def refuse(*args: Any, **kwargs: Any) -> None:
        raise DataError("PostgreSQL text fields cannot contain NUL (0x00) bytes")

    monkeypatch.setattr("apps.collection.api.items.list_items", refuse)
    response = api.get(f"/libraries/{library.pk}/items", {"q": "\x00"})
    assert response.status_code == 400
    assert response.json()["detail"]
