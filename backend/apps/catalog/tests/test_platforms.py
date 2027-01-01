from collections.abc import Callable
from io import BytesIO
from pathlib import Path
from typing import Any

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from PIL import Image

from apps.catalog.models import Platform, Release


def png() -> bytes:
    buffer = BytesIO()
    Image.new("RGBA", (2, 2), (255, 0, 0, 255)).save(buffer, "PNG")
    return buffer.getvalue()


def gif() -> bytes:
    buffer = BytesIO()
    Image.new("P", (2, 2)).save(buffer, "GIF")
    return buffer.getvalue()


SVG = b'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 8 8"><defs><path id="p" d="M0 0h8v8z"/></defs><use href="#p" fill="red"/></svg>'  # noqa: E501


def upload(api: Any, platform_id: str, content: bytes, name: str = "icon.svg") -> Any:
    return api.client.post(
        f"/api/catalog/platforms/{platform_id}/icon",
        {"file": SimpleUploadedFile(name, content)},
    )


def test_create_change_and_delete(api: Any) -> None:
    created = api.post(
        "/catalog/platforms",
        {"name": " Analogue Pocket ", "short_name": "Pocket", "manufacturer": {"name": "Analogue"},
         "release_year": 2021, "color": "#112233", "icon": "handheld", "igdb_id": 999},
    )  # fmt: skip
    assert created.status_code == 201, created.json()
    platform = created.json()
    assert platform["name"] == "Analogue Pocket"
    assert platform["manufacturer"] == platform["manufacturer_company"]["name"] == "Analogue"
    assert platform["slug"] == "analogue-pocket"
    assert (platform["color"], platform["icon"], platform["icon_url"]) == (
        "#112233",
        "handheld",
        None,
    )
    assert (platform["igdb_id"], platform["release_count"]) == (999, 0)
    assert api.post("/catalog/platforms", {"name": "Analogue Pocket"}).status_code == 409
    # Same slug base, different name: the slug gets a suffix.
    assert api.post("/catalog/platforms", {"name": "Analogue-Pocket"}).json()["slug"] == (
        "analogue-pocket-2"
    )

    path = f"/catalog/platforms/{platform['id']}"
    patched = api.patch(path, {"color": "", "icon": "", "igdb_id": None, "name": None}).json()
    assert (patched["color"], patched["icon"], patched["igdb_id"]) == ("", "", None)
    assert patched["name"] == "Analogue Pocket"
    assert Platform.objects.get(pk=platform["id"]).external_ids == {}
    assert api.patch(path, {"color": "red"}).status_code == 400
    assert api.patch(path, {"icon": "nintendo-logo"}).status_code == 400
    assert api.patch(path, {"name": "  "}).status_code == 400
    assert api.patch(path, {"name": "Nintendo Switch"}).status_code == 409
    assert api.get(path).json()["name"] == "Analogue Pocket"

    assert api.delete(path).status_code == 204
    assert api.get(path).status_code == 404


def test_platform_in_use_stays(
    api: Any, make_release: Callable[..., Release], switch: Platform
) -> None:
    make_release("Mario", switch)
    assert api.get(f"/catalog/platforms/{switch.pk}").json()["release_count"] == 1
    assert api.delete(f"/catalog/platforms/{switch.pk}").status_code == 409
    listed = api.get("/catalog/platforms").json()
    entry = next(p for p in listed if p["slug"] == "switch")
    assert {"color", "icon", "icon_url"} <= entry.keys()


def test_icon_upload(api: Any, switch: Platform) -> None:
    result = upload(api, str(switch.pk), SVG)
    assert result.status_code == 200, result.json()
    url = result.json()["icon_url"]
    assert url.startswith("/media/platforms/")
    assert url.endswith(".svg")
    # A raster icon replaces it (and the old file).
    old = Platform.objects.get(pk=switch.pk).icon_image.path
    raster = upload(api, str(switch.pk), png(), "icon.png").json()["icon_url"]
    assert raster.endswith(".png")
    assert not Path(old).exists()
    removed = api.delete(f"/catalog/platforms/{switch.pk}/icon").json()
    assert removed["icon_url"] is None
    assert api.delete(f"/catalog/platforms/{switch.pk}/icon").status_code == 200


@pytest.mark.parametrize(
    "content",
    [
        b'<svg xmlns="http://www.w3.org/2000/svg"><script>alert(1)</script></svg>',
        b'<svg xmlns="http://www.w3.org/2000/svg" onload="alert(1)"/>',
        b'<svg xmlns="http://www.w3.org/2000/svg"><a href="javascript:alert(1)"><path/></a></svg>',
        b'<svg xmlns="http://www.w3.org/2000/svg" xmlns:x="http://www.w3.org/1999/xlink">'
        b'<image x:href="https://evil.example/x.png"/></svg>',
        b'<svg xmlns="http://www.w3.org/2000/svg"><path style="fill:url(https://e.x/a)"/></svg>',
        b'<svg xmlns="http://www.w3.org/2000/svg"><foreignObject><div/></foreignObject></svg>',
    ],
)
def test_unsafe_svgs_rejected(api: Any, switch: Platform, content: bytes) -> None:
    result = upload(api, str(switch.pk), content)
    assert result.status_code == 400
    assert "Skripte oder Links" in result.json()["detail"]
    assert not Platform.objects.get(pk=switch.pk).icon_image


@pytest.mark.parametrize(
    ("content", "message"),
    [
        (b"<html><body/></html>", "kein Bild"),
        (b"<svg><unclosed", "kein Bild"),
        (gif(), "Nur SVG-, JPEG-"),
        (b"\x89PNG\r\n\x1a\n broken", "kein Bild"),
        (b"x" * (257 * 1024), "zu groß"),
    ],
)
def test_bad_icons_rejected(api: Any, switch: Platform, content: bytes, message: str) -> None:
    result = upload(api, str(switch.pk), content, "icon.bin")
    assert result.status_code == 400
    assert message in result.json()["detail"]


def test_platform_page_fields(api: Any, other_api: Any, switch: Platform) -> None:
    wii_u = Platform.objects.get(slug="wii-u")
    path = f"/catalog/platforms/{switch.pk}"
    patched = api.patch(
        path,
        {
            "descriptions": {"de": " Eine Konsole. ", "en": ""},
            "generation": 8,
            "discontinued": 2025,
            "predecessors": [str(wii_u.pk), str(switch.pk)],
        },
    )
    assert patched.status_code == 200, patched.json()
    page = patched.json()
    assert page["descriptions"] == {"de": "Eine Konsole."}
    assert (page["description"], page["description_language"]) == ("Eine Konsole.", "de")
    assert (page["generation"], page["discontinued"]) == (8, 2025)
    assert [p["id"] for p in page["predecessors"]] == [str(wii_u.pk)]  # never itself
    wii = api.get(f"/catalog/platforms/{wii_u.pk}").json()
    assert [p["name"] for p in wii["successors"]] == [switch.name]
    assert page["manufacturer_company"]["name"] == page["manufacturer"] == "Nintendo"
    assert api.patch(path, {"manufacturer": None}).json()["manufacturer_company"] is None

    for bad in ({"generation": 0}, {"discontinued": 99}, {"descriptions": {"no language": "?"}}):
        assert api.patch(path, bad).status_code == 400, bad
    unknown = "00000000-0000-0000-0000-000000000000"
    assert api.patch(path, {"predecessors": [unknown]}).status_code == 400
    assert api.patch(path, {"predecessors": []}).json()["predecessors"] == []
    assert other_api.patch(path, {"generation": 9}).status_code == 403


def test_platform_picture(api: Any, switch: Platform) -> None:
    path = f"/api/catalog/platforms/{switch.pk}/image"
    answer = api.client.post(path, {"file": SimpleUploadedFile("photo.png", png())})
    assert answer.status_code == 200
    assert answer.json()["image_url"].endswith(".png")
    switch.refresh_from_db()
    stored = Path(switch.image.path)
    assert stored.exists()
    assert api.client.delete(path).json()["image_url"] is None
    assert not stored.exists()


def test_platform_games(api: Any, switch: Platform, make_release: Callable[..., Release]) -> None:
    make_release("Zelda", switch)
    make_release("Mario", switch)
    make_release("Halo", Platform.objects.get(slug="xbox"))
    games = api.get(f"/catalog/platforms/{switch.pk}/games").json()
    assert sorted(w["title"] for w in games["works"]) == ["Mario", "Zelda"]
    assert games["related"] == []


def test_platform_photo_and_list(
    api: Any, switch: Platform, make_release: Callable[..., Release]
) -> None:
    make_release("Zelda", switch)
    make_release("Mario", switch)
    path = f"/api/catalog/platforms/{switch.pk}/photo"
    answer = api.client.post(path, {"file": SimpleUploadedFile("photo.png", png())})
    assert answer.status_code == 200
    assert answer.json()["photo_url"].endswith(".png")
    listed = {p["id"]: p for p in api.get("/catalog/platforms").json()}[str(switch.pk)]
    assert listed["photo_url"]
    assert listed["image_url"] is None
    assert listed["game_count"] == 2
    assert api.client.delete(path).json()["photo_url"] is None


def test_dark_icons_are_noted(api: Any, switch: Platform) -> None:
    """A black glyph is inverted on dark backgrounds; colour pictures stay as they are."""
    glyph = b'<svg xmlns="http://www.w3.org/2000/svg"><path d="M0 0h8v8z"/></svg>'
    assert upload(api, str(switch.pk), glyph).json()["icon_dark"] is True
    colourful = BytesIO()
    image = Image.new("RGBA", (8, 8), (0, 0, 0, 0))
    image.paste((230, 0, 18, 255), (0, 0, 6, 6))
    image.save(colourful, "PNG")
    assert upload(api, str(switch.pk), colourful.getvalue(), "i.png").json()["icon_dark"] is False
    assert upload(api, str(switch.pk), glyph).json()["icon_dark"] is True
    removed = api.client.delete(f"/api/catalog/platforms/{switch.pk}/icon").json()
    assert removed["icon_dark"] is False


def test_what_counts_as_a_dark_mark() -> None:
    from apps.core.services.images import is_dark_mark

    def svg(body: str) -> bytes:
        return f'<svg xmlns="http://www.w3.org/2000/svg">{body}</svg>'.encode()

    def raster(fill: tuple[int, int, int, int], transparent: bool = True) -> bytes:
        out = BytesIO()
        image = Image.new("RGBA", (8, 8), (0, 0, 0, 0) if transparent else (255, 255, 255, 255))
        image.paste(fill, (0, 0, 6, 6))
        image.save(out, "PNG")
        return out.getvalue()

    assert is_dark_mark(svg('<path d="M0 0"/>'))  # unfilled: black
    assert is_dark_mark(svg('<path fill="#111" d="M0 0"/><g style="fill:rgb(20, 20, 20)"/>'))
    assert not is_dark_mark(svg('<path fill="#e60012" d="M0 0"/>'))  # colour
    assert not is_dark_mark(svg('<path fill="white" d="M0 0"/><path fill="#fff"/>'))
    assert not is_dark_mark(svg("<g/>"))  # nothing drawn
    assert not is_dark_mark(b"<svg")  # broken
    assert is_dark_mark(raster((10, 10, 10, 255)))
    assert not is_dark_mark(raster((10, 10, 10, 255), transparent=False))  # a block
    assert not is_dark_mark(raster((0, 0, 0, 0)))  # empty
    assert not is_dark_mark(raster((200, 200, 200, 255)))
    assert not is_dark_mark(b"no picture")


def test_a_photo_makes_an_icon() -> None:
    from apps.core.services.images import make_icon

    photo = BytesIO()
    image = Image.new("RGB", (400, 200), (255, 255, 255))
    image.paste((20, 20, 20), (150, 50, 250, 150))  # the device, on white
    image.save(photo, "JPEG")
    with Image.open(BytesIO(make_icon(photo.getvalue()))) as icon:
        # Cut to the device (never scaled up), square, the white gone around it.
        assert icon.format == "PNG"
        assert icon.width == icon.height <= 110
        assert icon.getchannel("A").getpixel((icon.width // 2, icon.height // 2)) == 255
    wide = BytesIO()
    image = Image.new("RGB", (1200, 600), (250, 250, 250))
    image.paste((20, 20, 20), (100, 200, 1100, 400))
    image.save(wide, "PNG")
    with Image.open(BytesIO(make_icon(wide.getvalue()))) as icon:
        assert icon.size == (256, 256)
        assert icon.getchannel("A").getpixel((0, 0)) == 0  # padded, transparent
        assert icon.getchannel("A").getpixel((128, 128)) == 255
    # A busy background stays; SVGs and non-pictures are left alone.
    busy = BytesIO()
    noise = Image.effect_noise((64, 64), 90).convert("RGB")
    noise.save(busy, "PNG")
    with Image.open(BytesIO(make_icon(busy.getvalue()))) as icon:
        assert icon.getchannel("A").getpixel((0, 0)) == 255
    assert make_icon(b"<svg/>") == b"<svg/>"
    assert make_icon(b"junk") == b"junk"


# White all along the top, its lower edge curved; half as high as the strip in the middle.
STRIP = b'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 20"><path d="M0 0H100V10Q50 30 0 10Z" fill="#fff"/></svg>'  # noqa: E501


def test_frame_for_general_covers(api: Any, switch: Platform, settings: Any) -> None:
    """A graphic and where it goes: known platforms have the place, admins add the graphic
    and change both. Without either there is no frame."""
    path = f"/catalog/platforms/{switch.pk}"
    body = api.get(path).json()
    assert (body["cover_frame"], body["frame_size"], body["frame"]) == ("top-left", 22, None)

    def send(content: bytes, name: str = "frame.svg") -> Any:
        file = SimpleUploadedFile(name, content)
        return api.client.post(f"/api{path}/frame", {"file": file})

    body = send(STRIP).json()
    assert body["frame_aspect"] == 5
    assert body["frame_solid"]["top"] == pytest.approx(0.5, abs=0.02)
    assert body["frame_solid"]["bottom"] == 1
    frame = body["frame"]
    assert (frame["position"], frame["size"], frame["solid"]) == ("top-left", 22, 1)
    # Stored as it is: white belongs to a box, unlike to a logo.
    assert (Path(settings.MEDIA_ROOT) / frame["url"].split("/media/")[1]).read_bytes() == STRIP

    body = api.patch(path, {"cover_frame": "top", "frame_size": 30}).json()
    assert (body["frame"]["position"], body["frame"]["size"]) == ("top", 30)
    assert body["frame"]["solid"] == pytest.approx(0.5, abs=0.02)
    assert api.patch(path, {"cover_frame": None, "frame_size": None}).json()["frame"]["size"] == 30
    assert api.patch(path, {"frame_size": 90}).status_code == 400
    assert api.patch(path, {"cover_frame": "round"}).status_code == 422
    assert api.patch(path, {"cover_frame": ""}).json()["frame"] is None

    assert send(png(), "frame.png").json()["frame_solid"]["left"] == 1
    assert send(b"junk").status_code == 400
    assert send(SVG.replace(b"#p", b"https://example.org/p")).status_code == 400
    assert send(b"x" * (2048 * 1024 + 1)).status_code == 400
    assert api.client.delete(f"/api{path}/frame").json()["frame_url"] is None


def test_platform_games_show_that_platforms_box(
    api: Any, switch: Platform, make_release: Callable[..., Release]
) -> None:
    """Never another platform's cover: the release's own there, else the game's general one
    (to be framed), else none; the page's platform is named first."""
    other = Platform.objects.get(slug="ps5")
    path = f"/catalog/platforms/{switch.pk}/games"
    here = make_release("Both", switch)
    older = Release.objects.create(work=here.work, platform=other, release_date="2001-01-01")
    older.cover.save("ps5.png", SimpleUploadedFile("ps5.png", png()))

    def card(url: str = path) -> dict[str, Any]:
        return api.get(url).json()["works"][0]  # type: ignore[no-any-return]

    assert (card()["cover_url"], card()["cover_from_game"]) == (None, False)
    assert [p["slug"] for p in card()["platforms"]] == ["switch", "ps5"]
    there = card(f"/catalog/platforms/{other.pk}/games")
    assert there["cover_url"] == older.cover.url
    assert there["platforms"][0]["slug"] == "ps5"

    here.work.cover.save("art.png", SimpleUploadedFile("art.png", png()))
    assert (card()["cover_url"], card()["cover_from_game"]) == (here.work.cover.url, True)
    here.cover.save("switch.png", SimpleUploadedFile("switch.png", png()))
    assert (card()["cover_url"], card()["cover_from_game"]) == (here.cover.url, False)
