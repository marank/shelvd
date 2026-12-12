"""A cover from a pasted address: only the public internet is asked, and the plain border
around a shop's product photo is cut away."""

from __future__ import annotations

import socket
from collections.abc import Callable
from io import BytesIO
from typing import Any

import httpx
import pytest
from ninja.errors import HttpError
from PIL import Image

from apps.core.services import remote
from apps.core.services.images import trim_border


def picture(
    size: tuple[int, int],
    box: tuple[int, int, int, int],
    background: Any,
    image_format: str = "PNG",
    mode: str = "RGBA",
) -> bytes:
    """A red box on `background`."""
    image = Image.new(mode, size, background)
    image.paste((200, 20, 20, 255) if mode == "RGBA" else (200, 20, 20), box)
    out = BytesIO()
    image.save(out, image_format, quality=95)
    return out.getvalue()


def opened(data: bytes) -> Image.Image:
    return Image.open(BytesIO(data))


@pytest.mark.parametrize(
    ("background", "image_format", "mode"),
    [
        ((0, 0, 0, 0), "PNG", "RGBA"),  # see-through, like most shops' product photos
        ((255, 255, 255, 255), "PNG", "RGBA"),
        ((255, 255, 255), "JPEG", "RGB"),
        ((40, 40, 40), "WEBP", "RGB"),  # any one colour
    ],
)
def test_trims_the_plain_border(background: Any, image_format: str, mode: str) -> None:
    cut = opened(
        trim_border(picture((300, 200), (100, 10, 220, 190), background, image_format, mode))
    )
    assert cut.format == image_format
    assert abs(cut.width - 120) <= 2
    assert abs(cut.height - 180) <= 2


def test_leaves_other_pictures_alone() -> None:
    # No border: the picture fills its frame.
    full = picture((60, 90), (0, 0, 60, 90), (255, 255, 255, 255))
    assert trim_border(full) == full
    # Corners of different colours: a photo, not a border.
    photo = Image.new("RGB", (60, 90), "white")
    photo.paste((0, 0, 0), (0, 0, 30, 45))
    out = BytesIO()
    photo.save(out, "PNG")
    assert trim_border(out.getvalue()) == out.getvalue()
    # Next to nothing inside the border (a speck): rather the whole picture.
    speck = picture((300, 200), (10, 10, 14, 14), (255, 255, 255, 255))
    assert trim_border(speck) == speck
    blank = picture((30, 30), (0, 0, 0, 0), (255, 255, 255, 255))
    assert trim_border(blank) == blank
    assert trim_border(b"not a picture") == b"not a picture"


@pytest.mark.parametrize(
    "url",
    [
        "http://shop.example/cover.png",
        "ftp://shop.example/cover.png",
        "https:///cover.png",
        "https://user:secret@shop.example/cover.png",
        "https://shop.example:8443/cover.png",
        "https://shop.example:port/cover.png",
        "not an address",
    ],
)
def test_refuses_what_is_not_a_plain_https_address(url: str) -> None:
    with pytest.raises(HttpError) as refused:
        remote.fetch(url, 1000)
    assert refused.value.status_code == 400


def resolves_to(monkeypatch: pytest.MonkeyPatch, *addresses: str) -> None:
    def getaddrinfo(host: str, port: int, **kwargs: Any) -> list[Any]:
        if not addresses:
            raise socket.gaierror("unknown host")
        return [(socket.AF_INET, socket.SOCK_STREAM, 6, "", (a, port)) for a in addresses]

    monkeypatch.setattr(socket, "getaddrinfo", getaddrinfo)


@pytest.mark.parametrize(
    "addresses",
    [
        ("127.0.0.1",),
        ("10.0.0.5",),
        ("192.168.1.10",),
        ("169.254.169.254",),  # cloud metadata
        ("::1",),
        ("fe80::1%eth0",),
        ("93.184.216.34", "10.0.0.5"),  # one private address among public ones
        (),
    ],
)
def test_asks_only_public_hosts(
    monkeypatch: pytest.MonkeyPatch, addresses: tuple[str, ...]
) -> None:
    resolves_to(monkeypatch, *addresses)
    monkeypatch.setattr(remote, "_get", lambda *a: pytest.fail("asked a host that isn't public"))
    with pytest.raises(HttpError) as refused:
        remote.fetch("https://shop.example/cover.png", 1000)
    assert refused.value.status_code == 400


CLIENT = httpx.Client


def serve(
    monkeypatch: pytest.MonkeyPatch, handler: Callable[[httpx.Request], httpx.Response]
) -> list[httpx.Request]:
    """Answers the client's requests with `handler`; returns the requests made."""
    asked: list[httpx.Request] = []

    def answer(request: httpx.Request) -> httpx.Response:
        asked.append(request)
        return handler(request)

    monkeypatch.setattr(
        httpx, "Client", lambda **kwargs: CLIENT(transport=httpx.MockTransport(answer), **kwargs)
    )
    return asked


def test_connects_to_the_address_it_checked(monkeypatch: pytest.MonkeyPatch) -> None:
    resolves_to(monkeypatch, "93.184.216.34")
    asked = serve(monkeypatch, lambda request: httpx.Response(200, content=b"picture"))
    assert remote.fetch("https://shop.example/img/cover.png?size=big", 1000) == b"picture"
    (request,) = asked
    # The address, not the name again – which is still what the certificate must be for.
    assert str(request.url) == "https://93.184.216.34/img/cover.png?size=big"
    assert request.headers["host"] == "shop.example"
    assert request.extensions["sni_hostname"] == "shop.example"

    resolves_to(monkeypatch, "2606:2800:220:1:248:1893:25c8:1946")
    asked.clear()
    remote.fetch("https://shop.example", 1000)
    assert str(asked[0].url) == "https://[2606:2800:220:1:248:1893:25c8:1946]/"


def test_follows_a_few_redirects_checking_each(monkeypatch: pytest.MonkeyPatch) -> None:
    resolves_to(monkeypatch, "93.184.216.34")

    def answer(request: httpx.Request) -> httpx.Response:
        if request.headers["host"] == "shop.example":
            return httpx.Response(302, headers={"location": "https://cdn.example/c.png"})
        return httpx.Response(200, content=b"picture")

    asked = serve(monkeypatch, answer)
    assert remote.fetch("https://shop.example/cover", 1000) == b"picture"
    assert [r.headers["host"] for r in asked] == ["shop.example", "cdn.example"]

    # A redirect to something that isn't allowed, and one that never ends.
    serve(monkeypatch, lambda r: httpx.Response(302, headers={"location": "http://shop.example/"}))
    with pytest.raises(HttpError) as refused:
        remote.fetch("https://shop.example/cover", 1000)
    assert refused.value.status_code == 400
    asked = serve(monkeypatch, lambda r: httpx.Response(302, headers={"location": "/again"}))
    with pytest.raises(HttpError) as endless:
        remote.fetch("https://shop.example/cover", 1000)
    assert endless.value.status_code == 502
    assert len(asked) == remote.MAX_REDIRECTS + 1


def test_failures(monkeypatch: pytest.MonkeyPatch) -> None:
    resolves_to(monkeypatch, "93.184.216.34")
    serve(monkeypatch, lambda request: httpx.Response(404))
    with pytest.raises(HttpError, match="404") as missing:
        remote.fetch("https://shop.example/cover.png", 1000)
    assert missing.value.status_code == 502

    def unreachable(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("no route")

    serve(monkeypatch, unreachable)
    with pytest.raises(HttpError) as down:
        remote.fetch("https://shop.example/cover.png", 1000)
    assert down.value.status_code == 502
    # Nothing larger than the limit is kept.
    serve(monkeypatch, lambda request: httpx.Response(200, content=b"x" * 2000))
    with pytest.raises(HttpError) as large:
        remote.fetch("https://shop.example/cover.png", 1000)
    assert large.value.status_code == 400


def test_cover_from_an_address(monkeypatch: pytest.MonkeyPatch) -> None:
    photo = picture((300, 200), (100, 10, 220, 190), (0, 0, 0, 0))
    monkeypatch.setattr(remote, "fetch", lambda url, max_bytes: photo)
    cut = remote.cover_from("https://shop.example/cover.png", 10)
    assert (cut.name, cut.content_type) == ("cover.png", "image/png")
    assert opened(cut.read()).size == (120, 180)
    whole = remote.cover_from("https://shop.example/cover.png", 10, trim=False)
    assert opened(whole.read()).size == (300, 200)
    for other in (b"<html>", picture((30, 30), (0, 0, 9, 9), (255, 255, 255), "GIF", "RGB")):
        monkeypatch.setattr(remote, "fetch", lambda url, max_bytes, data=other: data)
        with pytest.raises(HttpError) as refused:
            remote.cover_from("https://shop.example/cover.png", 10)
        assert refused.value.status_code == 400
