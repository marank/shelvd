"""Usernames in any case: sign-in, the backend's edge cases and the API's guard."""

import pytest
from django.contrib.auth import authenticate
from django.db import IntegrityError, transaction
from django.test import Client

from apps.accounts.backends import CaseInsensitiveModelBackend
from apps.accounts.models import User


def test_login_with_the_username_in_another_case(user: User) -> None:
    client = Client()
    response = client.post(
        "/api/auth/login",
        {"username": "ALICE", "password": "pw-alice-123"},
        content_type="application/json",
    )
    assert response.status_code == 200
    assert response.json()["username"] == "alice"
    assert client.get("/api/auth/me").json()["id"] == str(user.pk)


def test_authenticate_edge_cases(user: User) -> None:
    assert authenticate(username="Alice", password="pw-alice-123") == user
    assert authenticate(username="Alice", password="wrong") is None
    assert authenticate(username="nobody", password="pw-alice-123") is None
    backend = CaseInsensitiveModelBackend()
    assert backend.authenticate(None, username="alice") is None
    assert backend.authenticate(None, password="pw-alice-123") is None
    user.is_active = False
    user.save()
    assert authenticate(username="alice", password="pw-alice-123") is None


def test_usernames_are_unique_regardless_of_case(db: None) -> None:
    User.objects.create_user("Bob", password="pw-upper-123")
    with pytest.raises(IntegrityError), transaction.atomic():
        User.objects.create_user("bob", password="pw-lower-123")
    assert authenticate(username="BOB", password="pw-upper-123") is not None
