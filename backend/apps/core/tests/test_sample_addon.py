"""The sample add-on (examples/addon-hello) as a package, loaded like on a server.

Runs with `just check-addons`, which builds the package and points ADDONS_DIR at it: the
build, discovery, the app on the `addons` path, its migration, router, translations and
frontend files in one go. Skipped in the normal test run, where no package is mounted.
"""

from __future__ import annotations

import os
import re
from typing import Any

import pytest
from django.apps import apps
from django.utils import translation

pytestmark = pytest.mark.skipif(
    not apps.is_installed("addons.hello") and not os.environ.get("ADDONS_DIR"),
    reason="needs the packaged sample add-on (just check-addons)",
)


def test_package_is_loaded(api: Any) -> None:
    rows = {row["name"]: row for row in api.get("/addons").json()}
    assert rows["hello"]["loaded"]
    assert rows["hello"]["problem"] == ""
    assert rows["hello"]["entry"] == "/api/addons/hello/web/index.js"
    assert rows["hello"]["styles"] == "/api/addons/hello/web/style.css"


def test_its_api_and_model_work(api: Any) -> None:
    created = api.post("/hello", {"text": "  Hi there  "})
    assert created.status_code == 201
    assert [row["text"] for row in api.get("/hello").json()] == ["Hi there"]


def test_its_translations_are_compiled(api: Any) -> None:
    with translation.override("de"):
        response = api.post("/hello", {"text": " "})
    assert response.status_code == 400
    assert response.json()["detail"] == "Schreib etwas, höchstens 200 Zeichen."


def test_its_frontend_shares_the_apps_modules(api: Any, settings: Any) -> None:
    settings.ADDONS_INTERNAL_URLS = {}
    entry = api.get("/addons/hello/web/index.js")
    assert entry.status_code == 200
    code = b"".join(entry.streaming_content).decode()
    assert "Hallo sagen" in code  # its texts travel with it
    files = [code]
    for name in sorted(set(re.findall(r'"\./([\w.-]+\.js)"', code))):
        chunk = api.get(f"/addons/hello/web/{name}")
        assert chunk.status_code == 200
        files.append(b"".join(chunk.streaming_content).decode())
    joined = "\n".join(files)
    assert 'globalThis.__shelvd_kit__["@shelvd/addon-kit"]' in joined
    for shared in ("vue", "vue-i18n", "@tanstack/vue-query", "@shelvd/addon-kit"):
        assert f'from "{shared}"' not in joined
        assert f'from"{shared}"' not in joined
    styles = b"".join(api.get("/addons/hello/web/style.css").streaming_content).decode()
    assert "--color-emerald-600:" in styles  # a colour only the add-on uses
