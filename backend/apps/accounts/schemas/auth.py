from typing import Any
from uuid import UUID

from ninja import Schema

from .preferences import PreferencesValues


class UserOut(Schema):
    id: UUID
    username: str
    email: str
    is_staff: bool
    # May add games to the catalog (unreviewed): admins and library editors.
    can_contribute: bool
    preferences: PreferencesValues = PreferencesValues()

    @staticmethod
    def resolve_can_contribute(obj: Any) -> bool:
        from apps.collection.services.access import can_contribute

        return can_contribute(obj)

    @staticmethod
    def resolve_preferences(obj: Any) -> dict[str, Any]:
        # A person who never changed a setting has no entry.
        kept = getattr(obj, "preferences", None)
        return kept.values if kept else {}


class LoginIn(Schema):
    username: str
    password: str


class RegisterIn(Schema):
    username: str
    email: str = ""
    password: str


class AuthOptionsOut(Schema):
    """What the sign-in page needs to know before anybody is signed in."""

    registration: bool
