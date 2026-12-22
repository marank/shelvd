"""Self-service sign-up: who may get an account and with which password."""

from __future__ import annotations

from ..models import User
from .accounts import AccountError
from .users import create_user


class RegistrationError(AccountError):
    """The account can't be created; `message` says why, in the request's language."""


def register_user(username: str, email: str, password: str) -> User:
    """Create a plain user. The username is free only if no one has it in any case."""
    try:
        return create_user(username, email, password)
    except AccountError as exc:
        raise RegistrationError(exc.message) from exc
