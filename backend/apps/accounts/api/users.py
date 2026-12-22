"""Accounts, kept by admins (`/api/users`)."""

from uuid import UUID

from django.db.models import QuerySet
from django.db.models.functions import Lower
from django.http import HttpRequest
from django.shortcuts import get_object_or_404
from django.utils.translation import gettext as _
from ninja import Router, Status
from ninja.errors import HttpError

from apps.core.api.errors import ErrorOut

from ..models import User
from ..schemas import AccountChange, AccountIn, AccountOut, NewPasswordIn
from ..selectors import is_admin
from ..services import AccountError, create_user, reset_password, update_user
from .auth import current_user

router = Router(tags=["users"])


def _admin(request: HttpRequest) -> User:
    user = current_user(request)
    if not is_admin(user):
        raise HttpError(403, _("Only admins keep the accounts."))
    return user


@router.get("", response=list[AccountOut])
def list_users(request: HttpRequest) -> QuerySet[User]:
    _admin(request)
    return User.objects.order_by(Lower("username"))


@router.post("", response={201: AccountOut, 400: ErrorOut})
def create(request: HttpRequest, payload: AccountIn) -> Status[User | dict[str, str]]:
    _admin(request)
    try:
        user = create_user(
            payload.username, payload.email, payload.password, admin=payload.is_staff
        )
    except AccountError as exc:
        return Status(400, {"detail": exc.message})
    return Status(201, user)


@router.get("{user_id}", response=AccountOut)
def detail(request: HttpRequest, user_id: UUID) -> User:
    _admin(request)
    return get_object_or_404(User, pk=user_id)


@router.patch("{user_id}", response={200: AccountOut, 400: ErrorOut})
def update(
    request: HttpRequest, user_id: UUID, payload: AccountChange
) -> Status[User | dict[str, str]]:
    actor = _admin(request)
    try:
        user = update_user(
            actor,
            get_object_or_404(User, pk=user_id),
            email=payload.email,
            admin=payload.is_staff,
            active=payload.is_active,
        )
    except AccountError as exc:
        return Status(400, {"detail": exc.message})
    return Status(200, user)


@router.post("{user_id}/password", response={204: None, 400: ErrorOut})
def password(
    request: HttpRequest, user_id: UUID, payload: NewPasswordIn
) -> Status[dict[str, str] | None]:
    _admin(request)
    try:
        reset_password(get_object_or_404(User, pk=user_id), payload.password)
    except AccountError as exc:
        return Status(400, {"detail": exc.message})
    return Status(204, None)
