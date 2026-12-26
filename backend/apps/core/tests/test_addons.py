"""The add-on seams in config: discovery and API routers."""

from pathlib import Path
from types import SimpleNamespace

from ninja import NinjaAPI, Router

from config.addons import installed, mount

router = Router()


@router.get("ping")
def ping(request: object) -> str:
    return "pong"


def test_installed_lists_packages_only(tmp_path: Path) -> None:
    (tmp_path / "demo").mkdir()
    (tmp_path / "demo" / "__init__.py").write_text("")
    (tmp_path / "stray.py").write_text("")
    (tmp_path / "notes").mkdir()  # no __init__.py: not a package
    assert installed(tmp_path) == ["addons.demo"]


def test_mount_adds_routers() -> None:
    api = NinjaAPI(urls_namespace="addons-test")
    with_routers = SimpleNamespace(
        name="addons.demo", api_routers=[("/demo", f"{__name__}:router")]
    )
    mount(api, [SimpleNamespace(name="apps.plain"), with_routers])
    assert any(prefix == "/demo" for prefix, _ in api._routers)
