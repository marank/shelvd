"""Clients a person let in by signing in (OAuth): the page that asks them, and the list
of what is connected. Session auth like the rest of the app – the client itself only ever
talks to the token endpoint (`urls.py`) and to `/api/mcp`."""

from urllib.parse import urlsplit
from uuid import UUID

from django.http import HttpRequest
from django.shortcuts import get_object_or_404
from ninja import Router, Status

from apps.accounts.api.auth import current_user
from apps.core.api.errors import ErrorOut

from ..models import Connection
from ..schemas import ConnectIn, ConnectionOut, ConnectOut, RedirectOut
from ..services import oauth, oauth_clients

router = Router(tags=["assistant"])
ERRORS = {400: ErrorOut, 404: ErrorOut}


@router.get("connect", response={200: ConnectOut, **ERRORS})
def asked(request: HttpRequest) -> dict[str, object]:
    """What the client in this page's address asks for. The query is the client's OAuth
    request, passed on as it came."""
    try:
        asking = oauth.asking(request)
    except oauth.SendBack as back:
        return {"redirect": back.url}
    application = asking.application
    host = oauth_clients.host_of(application.client_id)
    before = Connection.objects.filter(user=current_user(request), application=application).first()
    return {
        "client": {
            "name": application.name or host,
            "host": host,
            "redirect_host": urlsplit(asking.redirect).hostname or "",
            "local": oauth_clients.is_loopback(asking.redirect),
        },
        "library_ids": list(before.libraries.values_list("pk", flat=True)) if before else [],
    }


@router.post("connect", response={200: RedirectOut, **ERRORS})
def answer(request: HttpRequest, payload: ConnectIn) -> dict[str, str]:
    """The person's yes or no; the answer is where their browser goes next."""
    try:
        url = oauth.answer(request, current_user(request), payload.allow, payload.library_ids)
    except oauth.SendBack as back:
        url = back.url
    return {"redirect": url}


@router.get("connections", response=list[ConnectionOut])
def list_connections(request: HttpRequest) -> list[Connection]:
    connections = Connection.objects.filter(user=current_user(request))
    return list(
        connections.select_related("application")
        .prefetch_related("libraries")
        .order_by("created_at")
    )


@router.delete("connections/{connection_id}", response={204: None, **ERRORS})
def delete_connection(request: HttpRequest, connection_id: UUID) -> Status[None]:
    oauth.disconnect(get_object_or_404(Connection, pk=connection_id, user=current_user(request)))
    return Status(204, None)
