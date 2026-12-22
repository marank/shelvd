from typing import Any

from django.test import Client

from apps.accounts.models import User


def test_change_name_and_address(other_api: Any, other: User, user: User) -> None:
    changed = other_api.patch("/account", {"username": " Robin ", "email": "robin@example.com"})
    assert changed.status_code == 200
    assert changed.json()["username"] == "Robin"
    other.refresh_from_db()
    assert (other.username, other.email) == ("Robin", "robin@example.com")
    # Somebody else's name in any case, an empty one and no address are refused.
    assert other_api.patch("/account", {"username": "ALICE"}).status_code == 400
    assert other_api.patch("/account", {"username": " "}).status_code == 400
    assert other_api.patch("/account", {"email": "nowhere"}).status_code == 400
    # One's own name in another case is fine, and the address may be empty.
    assert other_api.patch("/account", {"username": "robin", "email": ""}).status_code == 200


def test_change_password_keeps_this_session_only(other: User) -> None:
    here, there = Client(), Client()
    here.force_login(other)
    there.force_login(other)

    def change(current: str, new: str) -> int:
        body = {"current": current, "new": new}
        sent = here.post("/api/account/password", body, content_type="application/json")
        return int(sent.status_code)

    assert change("wrong", "a-new-secret-77") == 400
    assert change("pw-bob-123", "short") == 400
    assert change("pw-bob-123", "a-new-secret-77") == 204
    other.refresh_from_db()
    assert other.check_password("a-new-secret-77")
    assert here.get("/api/auth/me").status_code == 200
    assert there.get("/api/auth/me").status_code == 401


def test_account_needs_a_session(anon_api: Any) -> None:
    assert anon_api.patch("/account", {"email": "x@example.com"}).status_code == 401
