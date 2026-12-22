"""A person's own account: name, e-mail address and password."""

from __future__ import annotations

from django.contrib.auth import password_validation
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.utils.translation import gettext as _

from ..models import User


class AccountError(Exception):
    """The account can't be changed like this; `message` says why, in the request's language."""

    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message


def free_name(username: str, user: User | None = None) -> str:
    """The name as it is stored. It is free only if nobody else has it in any case."""
    name = username.strip()
    taken = User.objects.filter(username__iexact=name)
    if user is not None:
        taken = taken.exclude(pk=user.pk)
    if not name or len(name) > 150 or taken.exists():
        raise AccountError(_("This username is not available."))
    return name


def address(email: str) -> str:
    value = email.strip()
    if value:
        try:
            validate_email(value)
        except ValidationError as exc:
            raise AccountError(_("This is not an e-mail address.")) from exc
    return value


def set_password(user: User, password: str) -> None:
    """Check the password against the rules and set it; the caller saves."""
    try:
        password_validation.validate_password(password, user)
    except ValidationError as exc:
        raise AccountError(" ".join(exc.messages)) from exc
    user.set_password(password)


def update_profile(user: User, *, username: str | None = None, email: str | None = None) -> User:
    if username is not None:
        user.username = free_name(username, user)
    if email is not None:
        user.email = address(email)
    user.save(update_fields=["username", "email"])
    return user


def change_password(user: User, current: str, new: str) -> None:
    """The person's own change: they have to know the present one."""
    if not user.check_password(current):
        raise AccountError(_("The current password is wrong."))
    set_password(user, new)
    user.save(update_fields=["password"])
