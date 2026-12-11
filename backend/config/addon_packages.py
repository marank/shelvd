"""Add-on packages: add-ons mounted next to the published image instead of built into it.

`ADDONS_DIR` (the image: /addons) holds one file per add-on, `<name>.addon`: a zip archive of

    addon.toml       name, version, kit, shelvd
    python/<name>/   the Django app, imported as addons.<name>
    web/             the built frontend: index.js, its chunks, style.css

It is unpacked once into a folder of the temp directory named after the file's checksum
(the container is read-only but for /data and /tmp), so every process of a start finds the
same folder and a replaced file gets a new one. A folder `<name>/` with the same content
works too: a package somebody unpacked themselves.

A package that doesn't fit – an archive that can't be unpacked safely, no readable manifest,
written for another shelvd version, there twice, or shadowed by an add-on built into this
image – is left out with its `problem`; shelvd starts without it. No Django imports here:
settings.py reads this before anything is set up.
"""

from __future__ import annotations

import hashlib
import os
import re
import shutil
import stat
import tomllib
import zipfile
from collections.abc import Collection
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

from packaging.specifiers import InvalidSpecifier, SpecifierSet

NAME = re.compile(r"[a-z][a-z0-9_]*")
SUFFIX = ".addon"
# More than any add-on needs; an archive beyond it is refused rather than filling /tmp,
# which is memory in the container.
MAX_UNPACKED_BYTES = 100 * 1024 * 1024
MAX_FILES = 5000

# Why a package is left out (the app translates these).
MANIFEST = "manifest"  # addon.toml is missing or wrong
VERSION = "version"  # written for another shelvd version
BUILTIN = "builtin"  # this image already contains an add-on of that name
ARCHIVE = "archive"  # the .addon file is no zip archive, or not one that is safe to unpack
DUPLICATE = "duplicate"  # there is a folder and a file, or two files, for that name


@dataclass(frozen=True)
class Package:
    name: str
    folder: Path
    version: str = ""
    kit: int | None = None  # major version of the add-on kit its frontend was built against
    requires: str = ""  # the shelvd versions it was written for, e.g. ">=1.4"
    problem: str = ""

    @property
    def loaded(self) -> bool:
        return not self.problem

    @property
    def python(self) -> Path:
        return self.folder / "python"

    @property
    def web(self) -> Path:
        return self.folder / "web"

    @property
    def has_python(self) -> bool:
        return (self.python / self.name / "__init__.py").is_file()

    @property
    def has_web(self) -> bool:
        return (self.web / "index.js").is_file()

    @property
    def has_styles(self) -> bool:
        return (self.web / "style.css").is_file()


def _read(folder: Path, shelvd: str, builtin: Collection[str]) -> Package:
    name = folder.name
    broken = Package(name=name, folder=folder, problem=MANIFEST)
    try:
        manifest = tomllib.loads((folder / "addon.toml").read_text(encoding="utf-8"))
    except OSError, tomllib.TOMLDecodeError, UnicodeDecodeError:
        return broken
    version, kit, requires = manifest.get("version"), manifest.get("kit"), manifest.get("shelvd")
    if (
        manifest.get("name") != name
        or not NAME.fullmatch(name)
        or not isinstance(version, str)
        or not isinstance(requires, str)
        or not (kit is None or (isinstance(kit, int) and not isinstance(kit, bool)))
    ):
        return broken
    package = Package(name=name, folder=folder, version=version, kit=kit, requires=requires)
    if package.has_web and kit is None:
        return broken
    try:
        fits = SpecifierSet(requires).contains(shelvd, prereleases=True)
    except InvalidSpecifier:
        return broken
    problem = BUILTIN if name in builtin else "" if fits else VERSION
    return Package(
        name=name, folder=folder, version=version, kit=kit, requires=requires, problem=problem
    )


class UnsafeArchiveError(Exception):
    """The archive holds something a package never does."""


def _checksum(file: Path) -> str:
    digest = hashlib.sha256()
    with file.open("rb") as handle:
        while chunk := handle.read(1024 * 1024):
            digest.update(chunk)
    return digest.hexdigest()[:20]


def _members(archive: zipfile.ZipFile) -> list[tuple[zipfile.ZipInfo, PurePosixPath]]:
    """The files to write, each with its checked path inside the package."""
    infos = [info for info in archive.infolist() if not info.is_dir()]
    if len(infos) > MAX_FILES or sum(info.file_size for info in infos) > MAX_UNPACKED_BYTES:
        raise UnsafeArchiveError("too large")
    members = []
    for info in infos:
        path = PurePosixPath(info.filename)
        if path.is_absolute() or ".." in path.parts or "\\" in info.filename:
            raise UnsafeArchiveError(f"path outside the package: {info.filename}")
        if stat.S_ISLNK(info.external_attr >> 16):
            raise UnsafeArchiveError(f"link: {info.filename}")
        members.append((info, path))
    return members


def _write(archive: zipfile.ZipFile, target: Path) -> None:
    for info, path in _members(archive):
        destination = target.joinpath(*path.parts)
        destination.parent.mkdir(parents=True, exist_ok=True)
        with archive.open(info) as source, destination.open("wb") as out:
            shutil.copyfileobj(source, out)


def unpack(file: Path, cache: Path) -> Path | None:
    """The folder `file` is unpacked in – `<cache>/<checksum>/<name>` – or None when it
    can't be unpacked. Several processes may do this at once: each writes its own folder
    and the first one to finish puts it in place."""
    name = file.name.removesuffix(SUFFIX)
    try:
        home = cache / _checksum(file)
        if not (home / name).is_dir():
            scratch = cache / f".tmp-{os.getpid()}-{home.name}"
            shutil.rmtree(scratch, ignore_errors=True)
            try:
                with zipfile.ZipFile(file) as archive:
                    _write(archive, scratch / name)
                (scratch / name).mkdir(parents=True, exist_ok=True)  # an empty archive
                scratch.rename(home)
            except OSError:
                if not (home / name).is_dir():  # not just another process being faster
                    raise
            finally:
                shutil.rmtree(scratch, ignore_errors=True)
    except OSError, zipfile.BadZipFile, UnsafeArchiveError:
        return None
    return home / name


def _prune(cache: Path, keep: Collection[Path]) -> None:
    """Folders of archives that are gone or were replaced."""
    if not cache.is_dir():
        return
    for entry in cache.iterdir():
        if entry not in keep and not entry.name.startswith(".tmp-"):
            shutil.rmtree(entry, ignore_errors=True)


def _entry(
    entry: Path, shelvd: str, builtin: Collection[str], cache: Path | None
) -> Package | None:
    """What one entry of the add-ons folder is: a package, or nothing of ours."""
    if entry.name.startswith("."):
        return None
    if entry.is_dir():
        return _read(entry, shelvd, builtin)
    if not entry.is_file() or not entry.name.endswith(SUFFIX):
        return None
    unpacked = unpack(entry, cache) if cache is not None else None
    if unpacked is None:
        return Package(entry.name.removesuffix(SUFFIX), entry, problem=ARCHIVE)
    return _read(unpacked, shelvd, builtin)


def discover(
    folder: Path | None, shelvd: str, builtin: Collection[str] = (), cache: Path | None = None
) -> list[Package]:
    """The packages in `folder`, by name; `builtin` are the add-ons the image contains.
    `.addon` files are unpacked into `cache` (without one they are left out)."""
    if folder is None or not folder.is_dir():
        return []
    packages: list[Package] = []
    for entry in sorted(folder.iterdir()):
        package = _entry(entry, shelvd, builtin, cache)
        if package is None:
            continue
        if any(package.name == other.name for other in packages):
            package = Package(package.name, entry, problem=DUPLICATE)
        packages.append(package)
    if cache is not None:
        _prune(cache, [p.folder.parent for p in packages if cache in p.folder.parents])
    return packages


def apps(packages: Collection[Package]) -> list[str]:
    """INSTALLED_APPS entries of the loaded packages with a backend part."""
    return [f"addons.{p.name}" for p in packages if p.loaded and p.has_python]
