"""Add-on packages (ADDONS_DIR): discovery, what is left out, and their frontend files."""

from __future__ import annotations

import importlib
import stat
import sys
import zipfile
from pathlib import Path
from typing import Any

import pytest

from apps.core.checks import addon_packages_left_out
from config import addon_packages
from config.addon_packages import Package, apps, discover, unpack


def make(
    folder: Path,
    name: str = "demo",
    manifest: str | None = None,
    *,
    python: bool = True,
    web: bool = True,
) -> Path:
    root = folder / name
    root.mkdir(parents=True)
    if manifest is None:
        manifest = f'name = "{name}"\nversion = "1.2.0"\nkit = 1\nshelvd = ">=0.1"\n'
    (root / "addon.toml").write_text(manifest)
    if python:
        (root / "python" / name).mkdir(parents=True)
        (root / "python" / name / "__init__.py").write_text("MARK = 'from the package'\n")
    if web:
        (root / "web").mkdir()
        (root / "web" / "index.js").write_text("export default {}\n")
        (root / "web" / "style.css").write_text(".a{}\n")
        (root / "web" / "page-abc123.js").write_text("export const page = 1\n")
    return root


def archive(package: Path, target: Path) -> Path:
    """`package` (a folder made by `make`) as the single file a server gets."""
    target.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as out:
        for path in sorted(package.rglob("*")):
            out.write(path, path.relative_to(package).as_posix())
    return target


def test_discover_reads_a_package(tmp_path: Path) -> None:
    make(tmp_path)
    (tmp_path / "notes.txt").write_text("")
    (tmp_path / ".hidden").mkdir()
    [package] = discover(tmp_path, "0.1.0")
    assert (package.name, package.version, package.kit, package.requires) == (
        "demo",
        "1.2.0",
        1,
        ">=0.1",
    )
    assert package.loaded
    assert package.has_python
    assert package.has_web
    assert package.has_styles
    assert apps([package]) == ["addons.demo"]


def test_discover_without_folder(tmp_path: Path) -> None:
    assert discover(None, "0.1.0") == []
    assert discover(tmp_path / "missing", "0.1.0") == []


def test_frontend_only_package_adds_no_app(tmp_path: Path) -> None:
    make(tmp_path, python=False)
    [package] = discover(tmp_path, "0.1.0")
    assert package.loaded
    assert apps([package]) == []


@pytest.mark.parametrize(
    "manifest",
    [
        "",  # nothing in it
        "name = [",  # not TOML
        'name = "other"\nversion = "1"\nkit = 1\nshelvd = ">=0.1"\n',  # another name
        'name = "demo"\nversion = 1\nkit = 1\nshelvd = ">=0.1"\n',  # version no text
        'name = "demo"\nversion = "1"\nkit = "1"\nshelvd = ">=0.1"\n',  # kit no number
        'name = "demo"\nversion = "1"\nkit = true\nshelvd = ">=0.1"\n',
        'name = "demo"\nversion = "1"\nshelvd = ">=0.1"\n',  # a frontend without kit
        'name = "demo"\nversion = "1"\nkit = 1\n',  # no shelvd range
        'name = "demo"\nversion = "1"\nkit = 1\nshelvd = "newer"\n',  # no range
    ],
)
def test_broken_manifest_is_left_out(tmp_path: Path, manifest: str) -> None:
    make(tmp_path, manifest=manifest)
    [package] = discover(tmp_path, "0.1.0")
    assert package.problem == "manifest"
    assert apps([package]) == []


def test_missing_manifest_and_bad_name_are_left_out(tmp_path: Path) -> None:
    (tmp_path / "empty").mkdir()
    make(tmp_path, name="Bad-Name")
    assert [p.problem for p in discover(tmp_path, "0.1.0")] == ["manifest", "manifest"]


def test_other_shelvd_version_is_left_out(tmp_path: Path) -> None:
    make(tmp_path, manifest='name = "demo"\nversion = "1"\nkit = 1\nshelvd = ">=2.0,<3"\n')
    assert discover(tmp_path, "1.9.0")[0].problem == "version"
    assert discover(tmp_path, "2.4.1")[0].loaded


def test_builtin_addon_wins(tmp_path: Path) -> None:
    make(tmp_path)
    assert discover(tmp_path, "0.1.0", builtin={"demo"})[0].problem == "builtin"


def test_left_out_packages_are_named_at_start(tmp_path: Path, settings: Any) -> None:
    settings.ADDON_PACKAGES = [
        Package("ok", tmp_path / "ok"),
        Package("old", tmp_path / "old", requires="<0.1", problem="version"),
        Package("bad", tmp_path / "bad", problem="manifest"),
    ]
    warnings = addon_packages_left_out()
    assert [w.id for w in warnings] == ["core.W002", "core.W002"]
    assert "'old'" in warnings[0].msg
    assert "<0.1" in warnings[0].msg
    assert "'bad'" in warnings[1].msg


def test_packages_join_the_addons_path(tmp_path: Path, settings: Any) -> None:
    make(tmp_path, name="pathdemo")
    make(tmp_path, name="leftout")
    loaded, left_out = discover(tmp_path, "0.1.0", builtin={"leftout"})[::-1]
    settings.ADDON_PACKAGES = [loaded, left_out]
    import addons

    before = list(addons.__path__)
    try:
        importlib.reload(addons)
        assert str(loaded.python) in addons.__path__
        assert str(left_out.python) not in addons.__path__
        module = importlib.import_module("addons.pathdemo")
        assert module.MARK == "from the package"
    finally:
        sys.modules.pop("addons.pathdemo", None)
        addons.__path__[:] = before


@pytest.fixture
def packages(tmp_path: Path, settings: Any) -> Path:
    make(tmp_path)
    make(tmp_path, name="bare", web=False)
    make(tmp_path, name="old", manifest='name = "old"\nversion = "3"\nkit = 1\nshelvd = "<0.1"\n')
    (tmp_path / "secret.txt").write_text("not part of any package's frontend")
    settings.ADDON_PACKAGES = discover(tmp_path, "0.1.0")
    return tmp_path


@pytest.mark.usefixtures("packages")
def test_list_names_every_package(api: Any) -> None:
    rows = {row["name"]: row for row in api.get("/addons").json()}
    assert rows["demo"] == {
        "name": "demo",
        "version": "1.2.0",
        "kit": 1,
        "requires": ">=0.1",
        "loaded": True,
        "problem": "",
        "entry": "/api/addons/demo/web/index.js",
        "styles": "/api/addons/demo/web/style.css",
    }
    assert rows["bare"]["entry"] is None
    assert rows["bare"]["styles"] is None
    assert (rows["old"]["loaded"], rows["old"]["problem"], rows["old"]["entry"]) == (
        False,
        "version",
        None,
    )


@pytest.mark.usefixtures("packages")
def test_list_and_files_need_a_session(anon_api: Any) -> None:
    assert anon_api.get("/addons").status_code == 401
    assert anon_api.get("/addons/demo/web/index.js").status_code == 401


@pytest.mark.usefixtures("packages")
def test_files_are_sent_directly_without_nginx(api: Any, settings: Any) -> None:
    settings.ADDONS_INTERNAL_URLS = {}
    entry = api.get("/addons/demo/web/index.js")
    assert entry.status_code == 200
    assert entry["Content-Type"] == "text/javascript"
    assert entry["Cache-Control"] == "private, no-cache"
    assert b"".join(entry.streaming_content) == b"export default {}\n"
    chunk = api.get("/addons/demo/web/page-abc123.js")
    assert chunk["Cache-Control"] == "private, max-age=31536000, immutable"
    assert api.get("/addons/demo/web/style.css")["Content-Type"] == "text/css"


def test_files_are_handed_to_nginx(api: Any, settings: Any, packages: Path) -> None:
    (packages / "demo" / "web" / "logo file.bin").write_bytes(b"\0")
    settings.ADDONS_INTERNAL_URLS = {
        "/_addons/unpacked/": packages / "cache",
        "/_addons/mounted/": packages,
    }
    response = api.get("/addons/demo/web/page-abc123.js")
    assert response.status_code == 200
    assert response["X-Accel-Redirect"] == "/_addons/mounted/demo/web/page-abc123.js"
    assert response["Content-Type"] == "text/javascript"
    assert response.content == b""
    other = api.get("/addons/demo/web/logo file.bin")
    assert other["X-Accel-Redirect"] == "/_addons/mounted/demo/web/logo%20file.bin"
    assert other["Content-Type"] == "application/octet-stream"


def test_unpacked_files_are_handed_to_nginx(api: Any, settings: Any, tmp_path: Path) -> None:
    archive(make(tmp_path / "src"), tmp_path / "addons" / "demo.addon")
    cache = tmp_path / "cache"
    settings.ADDON_PACKAGES = discover(tmp_path / "addons", "0.1.0", cache=cache)
    settings.ADDONS_INTERNAL_URLS = {
        "/_addons/unpacked/": cache,
        "/_addons/mounted/": tmp_path / "addons",
    }
    response = api.get("/addons/demo/web/index.js")
    [home] = cache.iterdir()
    assert response["X-Accel-Redirect"] == f"/_addons/unpacked/{home.name}/demo/web/index.js"


@pytest.mark.usefixtures("packages")
@pytest.mark.parametrize(
    "path",
    [
        "/addons/demo/web/missing.js",
        "/addons/demo/web/../addon.toml",  # outside the web folder
        "/addons/demo/web/../../secret.txt",
        "/addons/old/web/index.js",  # left out
        "/addons/unknown/web/index.js",
    ],
)
def test_nothing_but_loaded_frontends_is_served(api: Any, path: str) -> None:
    assert api.get(path).status_code == 404


# --- single-file packages (<name>.addon) ----------------------------------------------


def test_archive_is_unpacked_once_and_loaded(tmp_path: Path) -> None:
    addons, cache = tmp_path / "addons", tmp_path / "cache"
    file = archive(make(tmp_path / "src"), addons / "demo.addon")
    [package] = discover(addons, "0.1.0", cache=cache)
    assert package.loaded
    assert (package.name, package.version) == ("demo", "1.2.0")
    assert package.folder.parent.parent == cache
    assert package.has_python
    assert package.has_web
    assert apps([package]) == ["addons.demo"]
    # The same file again: the same folder, nothing written anew.
    marker = package.folder / "kept"
    marker.write_text("")
    assert discover(addons, "0.1.0", cache=cache) == [package]
    assert marker.exists()
    # A replaced file gets a new folder; the old one goes.
    (tmp_path / "src" / "demo" / "addon.toml").write_text(
        'name = "demo"\nversion = "1.3.0"\nkit = 1\nshelvd = ">=0.1"\n'
    )
    archive(tmp_path / "src" / "demo", file)
    [newer] = discover(addons, "0.1.0", cache=cache)
    assert newer.version == "1.3.0"
    assert newer.folder != package.folder
    assert not package.folder.exists()
    # The file is gone: so is its folder.
    file.unlink()
    assert discover(addons, "0.1.0", cache=cache) == []
    assert list(cache.iterdir()) == []


def test_archive_without_a_place_to_unpack_is_left_out(tmp_path: Path) -> None:
    archive(make(tmp_path / "src"), tmp_path / "addons" / "demo.addon")
    [package] = discover(tmp_path / "addons", "0.1.0")
    assert (package.name, package.problem) == ("demo", "archive")


def test_file_that_is_no_archive_is_left_out(tmp_path: Path) -> None:
    addons = tmp_path / "addons"
    addons.mkdir()
    (addons / "demo.addon").write_text("not a zip")
    (addons / "readme.txt").write_text("ignored")
    [package] = discover(addons, "0.1.0", cache=tmp_path / "cache")
    assert (package.name, package.problem, package.loaded) == ("demo", "archive", False)
    assert not (tmp_path / "cache").exists()


def unsafe(target: Path, name: str, *, link: bool = False) -> Path:
    target.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(target, "w") as out:
        info = zipfile.ZipInfo(name)
        if link:
            info.external_attr = (stat.S_IFLNK | 0o777) << 16
        out.writestr(info, "/etc/passwd" if link else "escaped")
    return target


@pytest.mark.parametrize(
    ("name", "link"),
    [("../outside.txt", False), ("/abs.txt", False), ("web\\..\\x", False), ("web/x", True)],
)
def test_archive_reaching_outside_is_refused(tmp_path: Path, name: str, link: bool) -> None:
    file = unsafe(tmp_path / "addons" / "demo.addon", name, link=link)
    cache = tmp_path / "cache"
    assert unpack(file, cache) is None
    assert not (tmp_path / "outside.txt").exists()
    assert [p for p in cache.rglob("*") if p.is_file()] == []
    assert discover(tmp_path / "addons", "0.1.0", cache=cache)[0].problem == "archive"


def test_archive_that_is_too_large_is_refused(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    file = archive(make(tmp_path / "src"), tmp_path / "addons" / "demo.addon")
    monkeypatch.setattr(addon_packages, "MAX_UNPACKED_BYTES", 10)
    assert unpack(file, tmp_path / "cache") is None
    monkeypatch.undo()
    monkeypatch.setattr(addon_packages, "MAX_FILES", 2)
    assert unpack(file, tmp_path / "cache") is None


def test_empty_archive_has_no_manifest(tmp_path: Path) -> None:
    (tmp_path / "addons").mkdir()
    with zipfile.ZipFile(tmp_path / "addons" / "demo.addon", "w"):
        pass
    [package] = discover(tmp_path / "addons", "0.1.0", cache=tmp_path / "cache")
    assert package.problem == "manifest"


def test_a_name_counts_once(tmp_path: Path) -> None:
    addons = tmp_path / "addons"
    make(addons)
    archive(make(tmp_path / "src"), addons / "demo.addon")
    first, second = discover(addons, "0.1.0", cache=tmp_path / "cache")
    assert (first.name, first.loaded) == ("demo", True)
    assert (second.name, second.problem) == ("demo", "duplicate")
    assert apps([first, second]) == ["addons.demo"]


def test_unpacking_survives_another_process_being_faster(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    file = archive(make(tmp_path / "src"), tmp_path / "addons" / "demo.addon")
    cache = tmp_path / "cache"
    real = Path.rename

    def too_late(self: Path, target: Path) -> Path:
        real(self, target)  # the other process put the folder in place …
        raise FileExistsError(target)  # … so ours finds it taken

    monkeypatch.setattr(Path, "rename", too_late)
    folder = unpack(file, cache)
    assert folder is not None
    assert (folder / "addon.toml").is_file()
    assert [p.name for p in cache.iterdir() if p.name.startswith(".tmp-")] == []


def test_unpacking_that_fails_leaves_nothing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    file = archive(make(tmp_path / "src"), tmp_path / "addons" / "demo.addon")

    def full(self: Path, target: Path) -> Path:
        raise OSError("no space left")

    monkeypatch.setattr(Path, "rename", full)
    assert unpack(file, tmp_path / "cache") is None
    assert list((tmp_path / "cache").iterdir()) == []
