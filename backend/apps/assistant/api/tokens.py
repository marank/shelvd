"""A person's own access tokens for AI clients (session auth, like the rest of the app)."""

from uuid import UUID

from django.http import HttpRequest
from django.shortcuts import get_object_or_404
from ninja import Router, Status

from apps.accounts.api.auth import current_user
from apps.core.api.errors import ErrorOut

from ..models import AccessToken
from ..schemas import TokenCreatedOut, TokenIn, TokensOut
from ..services import oauth
from ..services import tokens as service

router = Router(tags=["assistant"])
ERRORS = {400: ErrorOut, 404: ErrorOut}


@router.get("tokens", response=TokensOut)
def list_tokens(request: HttpRequest) -> dict[str, object]:
    tokens = AccessToken.objects.filter(user=current_user(request)).prefetch_related("libraries")
    return {
        "enabled": service.enabled(),
        "sign_in": oauth.enabled(),
        "tokens": list(tokens.order_by("created_at")),
    }


@router.post("tokens", response={201: TokenCreatedOut, **ERRORS})
def create_token(request: HttpRequest, payload: TokenIn) -> Status[dict[str, object]]:
    """A new token. Its secret is in this answer and nowhere afterwards."""
    token, secret = service.create_token(current_user(request), payload.name, payload.library_ids)
    return Status(201, {"token": token, "secret": secret})


@router.delete("tokens/{token_id}", response={204: None, **ERRORS})
def delete_token(request: HttpRequest, token_id: UUID) -> Status[None]:
    get_object_or_404(AccessToken, pk=token_id, user=current_user(request)).delete()
    return Status(204, None)
