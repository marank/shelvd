#!/usr/bin/env python3
"""
Builds an add-on's package: the one file a server puts next to the published image
(docs/concept-addons.md).

    just addon-package <add-on folder> [<output folder>]

The add-on folder holds `addon.toml`, `backend/<name>/` (the Django app) and
`frontend/<name>/` (index.ts, locales/) – either part may be missing. The result is
`<output>/<name>.addon`: a zip archive of addon.toml, python/<name>/ (translations
compiled, tests left out) and web/ (built with frontend/addon-kit/vite.config.ts).

Only the standard library; needs the frontend's packages installed (`just setup-frontend`)
for an add-on with a frontend, and gettext's msgfmt for one with translations.
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
import tempfile
import tomllib
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
NAME = re.compile(r"[a-z][a-z0-9_]*")


def fail(message: str) -> None:
    sys.exit(f"addon-package: {message}")


def manifest(source: Path) -> dict[str, object]:
    path = source / "addon.toml"
    if not path.is_file():
        fail(f"{path} is missing (name, version, kit, shelvd).")
    data = tomllib.loads(path.read_text(encoding="utf-8"))
    name = data.get("name")
    if not isinstance(name, str) or not NAME.fullmatch(name):
        fail(f"{path}: name must be lower case letters, digits and underscores.")
    for key in ("version", "shelvd"):
        if not isinstance(data.get(key), str):
            fail(f"{path}: {key} is missing.")
    return data


def package_python(source: Path, target: Path) -> None:
    shutil.copytree(
        source, target, ignore=shutil.ignore_patterns("__pycache__", "*.pyc", "*.mo", "tests")
    )
    for po in sorted(target.rglob("*.po")):
        subprocess.run(["msgfmt", "--check-format", "-o", po.with_suffix(".mo"), po], check=True)


def package_web(source: Path, target: Path) -> None:
    subprocess.run(
        ["pnpm", "exec", "vite", "build", "--config", "addon-kit/vite.config.ts"],
        cwd=ROOT / "frontend",
        env={**os.environ, "ADDON_SRC": str(source), "ADDON_OUT": str(target)},
        check=True,
    )


def archive(folder: Path, file: Path) -> None:
    """`folder`'s content as a zip archive, the same bytes for the same content."""
    with zipfile.ZipFile(file, "w", zipfile.ZIP_DEFLATED) as out:
        for path in sorted(p for p in folder.rglob("*") if p.is_file()):
            info = zipfile.ZipInfo(path.relative_to(folder).as_posix(), date_time=(1980, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            out.writestr(info, path.read_bytes())


def main() -> None:
    if len(sys.argv) not in (2, 3):
        fail("usage: package_addon.py <add-on folder> [<output folder>]")
    source = Path(sys.argv[1]).resolve()
    out = Path(sys.argv[2] if len(sys.argv) == 3 else "addon-packages").resolve()
    data = manifest(source)
    name = str(data["name"])
    python, web = source / "backend" / name, source / "frontend" / name
    has_python, has_web = (python / "__init__.py").is_file(), (web / "index.ts").is_file()
    if not has_python and not has_web:
        fail(f"{source} has neither backend/{name}/__init__.py nor frontend/{name}/index.ts.")
    if has_web and not isinstance(data.get("kit"), int):
        fail("addon.toml: kit is missing (KIT_VERSION in frontend/src/addon-kit/shared.ts).")

    out.mkdir(parents=True, exist_ok=True)
    file = out / f"{name}.addon"
    with tempfile.TemporaryDirectory() as scratch:
        target = Path(scratch) / name
        target.mkdir()
        shutil.copy(source / "addon.toml", target / "addon.toml")
        if has_python:
            package_python(python, target / "python" / name)
        if has_web:
            package_web(web, target / "web")
        archive(target, file)
    parts = " and ".join(part for part, there in (("python", has_python), ("web", has_web)) if there)
    print(f"addon-package: {file} ({name} {data['version']}: {parts}, {file.stat().st_size // 1024} kB)")


if __name__ == "__main__":
    main()
