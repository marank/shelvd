from typing import Any

from django.test import Client

from apps.accounts.models import User


def test_only_admins_keep_accounts(other_api: Any, user: User) -> None:
    assert other_api.get("/users").status_code == 403
    assert other_api.get(f"/users/{user.pk}").status_code == 403
    new = {"username": "robin", "password": "a-new-secret-77"}
    assert other_api.post("/users", new).status_code == 403
    assert other_api.patch(f"/users/{user.pk}", {"is_staff": False}).status_code == 403
    assert other_api.post(f"/users/{user.pk}/password", {"password": "x"}).status_code == 403


def test_list_and_add(api: Any, user: User, other: User) -> None:
    assert [row["username"] for row in api.get("/users").json()] == ["alice", "bob"]
    added = api.post(
        "/users", {"username": "Robin", "email": "robin@example.com", "password": "a-new-secret-77"}
    )
    assert added.status_code == 201
    row = added.json()
    assert (row["is_staff"], row["is_active"], row["last_login"]) == (False, True, None)
    assert api.get(f"/users/{row['id']}").json()["email"] == "robin@example.com"
    assert Client().login(username="robin", password="a-new-secret-77")
    # Taken in any case, a weak password, no address.
    for wrong in (
        {"username": "ROBIN", "password": "a-new-secret-77"},
        {"username": "kim", "password": "123"},
        {"username": "kim", "password": "a-new-secret-77", "email": "nowhere"},
    ):
        assert api.post("/users", wrong).status_code == 400
    assert not User.objects.filter(username="kim").exists()


def test_rights_and_locking(api: Any, user: User, other: User) -> None:
    theirs = Client()
    theirs.force_login(other)
    made = api.patch(f"/users/{other.pk}", {"is_staff": True, "email": "b@example.com"})
    assert made.status_code == 200
    assert (made.json()["is_staff"], made.json()["email"]) == (True, "b@example.com")
    locked = api.patch(f"/users/{other.pk}", {"is_active": False})
    assert locked.json()["is_active"] is False
    # Locked means out at once, and no way back in.
    assert theirs.get("/api/auth/me").status_code == 401
    assert not Client().login(username="bob", password="pw-bob-123")
    assert api.patch(f"/users/{other.pk}", {"email": "nowhere"}).status_code == 400


def test_nobody_locks_themselves_out(api: Any, user: User) -> None:
    assert api.patch(f"/users/{user.pk}", {"is_staff": False}).status_code == 400
    assert api.patch(f"/users/{user.pk}", {"is_active": False}).status_code == 400
    assert api.patch(f"/users/{user.pk}", {"email": "a@example.com"}).status_code == 200
    user.refresh_from_db()
    assert user.is_staff
    assert user.is_active


def test_new_password_ends_their_sessions(api: Any, other: User) -> None:
    theirs = Client()
    theirs.force_login(other)
    assert api.post(f"/users/{other.pk}/password", {"password": "123"}).status_code == 400
    assert (
        api.post(f"/users/{other.pk}/password", {"password": "a-new-secret-77"}).status_code == 204
    )
    assert theirs.get("/api/auth/me").status_code == 401
    assert Client().login(username="bob", password="a-new-secret-77")
