"""Accounts as an admin keeps them: adding people, rights, locking, a new password."""

from __future__ import annotations

from django.db import transaction
from django.utils.translation import gettext as _

from ..models import User
from .accounts import AccountError, address, free_name, set_password


@transaction.atomic
def create_user(username: str, email: str, password: str, *, admin: bool = False) -> User:
    user = User(username=free_name(username), email=address(email), is_staff=admin)
    set_password(user, password)
    user.save()
    return user


def update_user(
    actor: User,
    user: User,
    *,
    email: str | None = None,
    admin: bool | None = None,
    active: bool | None = None,
) -> User:
    """Nobody locks themselves out or gives up being admin: so one admin always remains."""
    if user.pk == actor.pk and (admin is False or active is False):
        raise AccountError(_("You can't take this from your own account."))
    if email is not None:
        user.email = address(email)
    if admin is not None:
        user.is_staff = admin
    if active is not None:
        user.is_active = active
    user.save(update_fields=["email", "is_staff", "is_active"])
    return user


def reset_password(user: User, password: str) -> None:
    """A new password from an admin; the person's sessions end with the old one."""
    set_password(user, password)
    user.save(update_fields=["password"])
