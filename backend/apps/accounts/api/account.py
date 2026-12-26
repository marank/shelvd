"""The signed-in person's own account (`/api/account`)."""

from django.contrib.auth import update_session_auth_hash
from django.http import HttpRequest
from ninja import Router, Status

from apps.core.api.errors import ErrorOut

from ..models import User
from ..schemas import AccountPatch, PasswordIn, PreferencesValues, UserOut
from ..services import AccountError, change_password, save_preferences, update_profile
from .auth import current_user

router = Router(tags=["account"])


@router.patch("", response={200: UserOut, 400: ErrorOut})
def update(request: HttpRequest, payload: AccountPatch) -> Status[User | dict[str, str]]:
    try:
        user = update_profile(current_user(request), **payload.dict(exclude_unset=True))
    except AccountError as exc:
        return Status(400, {"detail": exc.message})
    return Status(200, user)


@router.patch("preferences", response={204: None, 400: ErrorOut})
def preferences(request: HttpRequest, payload: PreferencesValues) -> Status[dict[str, str] | None]:
    """Only what is sent changes. `GET /api/auth/me` gives them back."""
    try:
        save_preferences(current_user(request), payload.dict(exclude_unset=True))
    except AccountError as exc:
        return Status(400, {"detail": exc.message})
    return Status(204, None)


@router.post("password", response={204: None, 400: ErrorOut})
def password(request: HttpRequest, payload: PasswordIn) -> Status[dict[str, str] | None]:
    """Every other session of the person ends; this one goes on."""
    user = current_user(request)
    try:
        change_password(user, payload.current, payload.new)
    except AccountError as exc:
        return Status(400, {"detail": exc.message})
    update_session_auth_hash(request, user)
    return Status(204, None)
