from typing import Any

import pytest

from apps.accounts.models import User
from apps.collection.models import Library, LibraryMember, Role


@pytest.fixture
def member(library: Library, other: User) -> LibraryMember:
    return LibraryMember.objects.create(library=library, user=other, role=Role.VIEWER)


def _add(api: Any, library: Library, **values: Any) -> Any:
    return api.post(f"/libraries/{library.pk}/overviews", {"name": "Regal", **values})


def _names(api: Any, library: Library) -> list[str]:
    return [o["name"] for o in api.get(f"/libraries/{library.pk}/overviews").json()]


def test_members_see_what_is_shared(
    api: Any, other_api: Any, library: Library, member: LibraryMember
) -> None:
    path = f"/libraries/{library.pk}/overviews"
    view = _add(api, library, group_by=["platform.name"]).json()
    assert view["show_folders"] is True
    assert (view["mine"], view["shared"], view["for_viewers"]) == (True, False, True)
    assert _names(other_api, library) == []
    assert other_api.patch(f"{path}/{view['id']}", {"name": "X"}).status_code == 404

    assert api.patch(f"{path}/{view['id']}", {"shared": True}).json()["shared"] is True
    api.patch(f"{path}/{view['id']}", {"show_folders": False})
    _add(other_api, library, name="Zuletzt")
    own, seen = other_api.get(path).json()
    assert (own["name"], own["mine"]) == ("Zuletzt", True)
    assert (seen["mine"], seen["owner"], seen["group_by"]) == (False, "alice", ["platform.name"])

    assert seen["show_folders"] is False

    # It stays its person's.
    assert other_api.patch(f"{path}/{view['id']}", {"name": "X"}).status_code == 403
    assert other_api.patch(f"{path}/{view['id']}", {"shared": False}).status_code == 403
    assert other_api.delete(f"{path}/{view['id']}").status_code == 403

    # Hidden for one, not for the others.
    assert other_api.put(f"{path}/{view['id']}/hidden", {"hidden": True}).status_code == 204
    assert other_api.get(path).json()[1]["hidden"] is True
    assert api.get(path).json()[-1]["hidden"] is False
    other_api.put(f"{path}/{view['id']}/hidden", {"hidden": False})
    assert other_api.get(path).json()[1]["hidden"] is False


def test_who_may_share(api: Any, other_api: Any, library: Library, member: LibraryMember) -> None:
    path = f"/libraries/{library.pk}/overviews"
    assert _add(other_api, library, shared=True).status_code == 403
    view = _add(other_api, library).json()
    assert other_api.patch(f"{path}/{view['id']}", {"shared": True}).status_code == 403

    LibraryMember.objects.filter(pk=member.pk).update(role=Role.EDITOR)
    assert other_api.patch(f"{path}/{view['id']}", {"shared": True}).status_code == 200
    assert "Regal" in _names(api, library)
    # Shared only while they may share.
    LibraryMember.objects.filter(pk=member.pk).update(role=Role.VIEWER)
    assert "Regal" not in _names(api, library)
    LibraryMember.objects.filter(pk=member.pk).update(role=Role.EDITOR)

    # The library's owner may end it, nothing else.
    assert api.patch(f"{path}/{view['id']}", {"shared": False, "name": "X"}).status_code == 403
    assert api.patch(f"{path}/{view['id']}", {"shared": False}).json()["shared"] is False
    assert "Regal" not in _names(api, library)
    assert _names(other_api, library) == ["Regal"]


def test_viewers_get_nothing_about_money_or_borrowers(
    api: Any, other_api: Any, library: Library, member: LibraryMember
) -> None:
    dear = _add(api, library, name="Teuer", filters=["copy.value>=100"], shared=True).json()
    assert dear["for_viewers"] is False
    _add(
        api,
        library,
        name="Nach Wert",
        shared=True,
        group_by=["loan.to", "platform.name"],
        section="loan.to",
        sort="-copy.value,game.title",
    )
    path = f"/libraries/{library.pk}/overviews"
    [seen] = other_api.get(path).json()
    assert seen["name"] == "Nach Wert"
    assert (seen["group_by"], seen["section"]) == (["platform.name"], "")
    assert seen["sort"] == "game.title"
    assert other_api.put(f"{path}/{dear['id']}/hidden", {"hidden": True}).status_code == 404
    # Editors see both as they are.
    LibraryMember.objects.filter(pk=member.pk).update(role=Role.EDITOR)
    assert {"Teuer", "Nach Wert"} <= set(_names(other_api, library))
