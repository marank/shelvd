"""The add-on packages of this server (config/addon_packages.py) and their frontend files."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from urllib.parse import quote

from django.conf import settings

from config.addon_packages import Package


@dataclass(frozen=True)
class AddonInfo:
    name: str
    version: str
    kit: int | None
    requires: str
    loaded: bool
    problem: str
    entry: str | None  # address of the frontend's entry module
    styles: str | None


def _info(package: Package) -> AddonInfo:
    base = f"/api/addons/{package.name}/web/"
    web = package.loaded and package.has_web
    return AddonInfo(
        name=package.name,
        version=package.version,
        kit=package.kit,
        requires=package.requires,
        loaded=package.loaded,
        problem=package.problem,
        entry=f"{base}index.js" if web else None,
        styles=f"{base}style.css" if web and package.has_styles else None,
    )


def addon_packages() -> list[AddonInfo]:
    return [_info(package) for package in settings.ADDON_PACKAGES]


def web_file(name: str, path: str) -> Path | None:
    """A file of a loaded package's frontend; None for anything outside its web folder."""
    for package in settings.ADDON_PACKAGES:
        if package.name == name and package.loaded:
            root = package.web.resolve()
            target = (root / path).resolve()
            if target.is_relative_to(root) and target.is_file():
                return target
    return None


def internal_url(target: Path) -> str | None:
    """Where nginx finds `target` (settings.ADDONS_INTERNAL_URLS); None without nginx."""
    for prefix, root in settings.ADDONS_INTERNAL_URLS.items():
        if target.is_relative_to(root.resolve()):
            return prefix + quote(target.relative_to(root.resolve()).as_posix())
    return None
