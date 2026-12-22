"""No side effects beyond our own responses: behind a TLS proxy the app neither redirects
to https nor sends HSTS – both are the proxy's job."""

import importlib.util
import struct
import zlib
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import DataError
from django.test import Client, override_settings

from apps.collection.models import Item, Library

SETTINGS = Path(__file__).resolve().parents[3] / "config" / "settings.py"


def production_settings(monkeypatch: pytest.MonkeyPatch) -> ModuleType:
    """config/settings.py evaluated as in production behind a TLS proxy."""
    monkeypatch.setenv("DEBUG", "false")
    monkeypatch.setenv("APP_URLS", "https://app.example.com")
    monkeypatch.setenv("SECRET_KEY", "test-only-not-secret-but-long-and-random-enough-0123456789")
    spec = importlib.util.spec_from_file_location("config.production_probe", SETTINGS)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def production(monkeypatch: pytest.MonkeyPatch) -> Any:
    module = production_settings(monkeypatch)
    security = {name: value for name, value in vars(module).items() if name.startswith("SECURE_")}
    with override_settings(
        DEBUG=False,
        ALLOWED_HOSTS=module.ALLOWED_HOSTS,
        SESSION_COOKIE_SECURE=module.SESSION_COOKIE_SECURE,
        CSRF_COOKIE_SECURE=module.CSRF_COOKIE_SECURE,
        **security,
    ):
        yield module


def test_settings_leave_redirect_and_hsts_to_the_proxy(production: Any) -> None:
    assert production.SECURE_PROXY_SSL_HEADER == ("HTTP_X_FORWARDED_PROTO", "https")
    assert production.SESSION_COOKIE_SECURE is True
    assert production.CSRF_COOKIE_SECURE is True
    assert not getattr(production, "SECURE_SSL_REDIRECT", False)
    assert not getattr(production, "SECURE_HSTS_SECONDS", 0)
    # Of Django's own security checks only these two; what else is silenced belongs to a
    # library (OAuth's redirects to the person's own computer, see the settings).
    silenced = {name for name in production.SILENCED_SYSTEM_CHECKS if name.startswith("security.")}
    assert silenced == {"security.W004", "security.W008"}


@pytest.mark.django_db
def test_https_through_the_proxy_gets_no_hsts(production: Any) -> None:
    response = Client().get(
        "/api/health", HTTP_HOST="app.example.com", headers={"X-Forwarded-Proto": "https"}
    )
    assert response.status_code == 200
    assert "Strict-Transport-Security" not in response.headers


@pytest.mark.django_db
def test_plain_http_is_answered_not_redirected(production: Any) -> None:
    for path in ("/api/health", "/api/auth/me"):
        response = Client().get(path, HTTP_HOST="app.example.com")
        assert response.status_code in {200, 401}, path
        assert "Location" not in response.headers
        assert "Strict-Transport-Security" not in response.headers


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
