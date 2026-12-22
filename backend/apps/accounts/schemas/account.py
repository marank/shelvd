from datetime import datetime
from uuid import UUID

from ninja import Schema


class AccountPatch(Schema):
    username: str | None = None
    email: str | None = None


class PasswordIn(Schema):
    current: str
    new: str


class AccountOut(Schema):
    """An account as admins see it."""

    id: UUID
    username: str
    email: str
    is_staff: bool
    is_active: bool
    date_joined: datetime
    last_login: datetime | None


class AccountIn(Schema):
    username: str
    email: str = ""
    password: str
    is_staff: bool = False


class AccountChange(Schema):
    email: str | None = None
    is_staff: bool | None = None
    is_active: bool | None = None


class NewPasswordIn(Schema):
    password: str
