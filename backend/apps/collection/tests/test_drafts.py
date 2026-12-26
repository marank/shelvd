from typing import Any
from uuid import uuid4

import pytest

from apps.collection.models import Draft, Library
from apps.collection.services import drafts


def test_drafts_are_kept_changed_and_dropped(api: Any, library: Library) -> None:
    own = f"/drafts?library_id={library.pk}"
    for key in ("a", "b"):
        body = {"library_id": str(library.pk), "payload": {"title": key}}
        assert api.put(f"/drafts/{key}", body).status_code == 200
    changed = {"library_id": str(library.pk), "payload": {"title": "A"}}
    assert api.put("/drafts/a", changed).status_code == 200
    assert api.get(own).json() == [
        {"key": "b", "payload": {"title": "b"}},
        {"key": "a", "payload": {"title": "A"}},
    ]
    # Without a library it is a list of its own.
    assert api.put("/drafts/c", {"payload": {}}).status_code == 200
    assert [d["key"] for d in api.get("/drafts").json()] == ["c"]
    assert api.delete("/drafts/a").status_code == 204
    assert api.delete("/drafts/a").status_code == 204
    assert [d["key"] for d in api.get(own).json()] == ["b"]


def test_drafts_are_their_owners_alone(api: Any, other_api: Any, library: Library) -> None:
    body = {"library_id": str(library.pk), "payload": {"title": "mine"}}
    assert api.put("/drafts/a", body).status_code == 200
    assert other_api.get(f"/drafts?library_id={library.pk}").json() == []
    assert other_api.put("/drafts/a", body).status_code == 404
    other_api.delete("/drafts/a")
    assert Draft.objects.get().payload == {"title": "mine"}


def test_drafts_have_limits(
    api: Any, anon_api: Any, library: Library, monkeypatch: pytest.MonkeyPatch
) -> None:
    assert api.put("/drafts/a", {"payload": {"x": "x" * 20_000}}).status_code == 400
    assert api.put(f"/drafts/{'k' * 65}", {"payload": {}}).status_code == 400
    assert api.put("/drafts/a", {"library_id": str(uuid4()), "payload": {}}).status_code == 404
    monkeypatch.setattr(drafts, "MAX_DRAFTS", 1)
    assert api.put("/drafts/a", {"payload": {}}).status_code == 200
    assert api.put("/drafts/b", {"payload": {}}).status_code == 400
    assert api.put("/drafts/a", {"payload": {"x": 1}}).status_code == 200
    assert anon_api.get("/drafts").status_code == 401
