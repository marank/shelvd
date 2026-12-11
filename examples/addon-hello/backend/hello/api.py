from __future__ import annotations

from datetime import datetime
from uuid import UUID

from django.http import HttpRequest
from django.utils.translation import gettext as _
from ninja import Router, Schema, Status
from ninja.errors import HttpError

from .models import Greeting

router = Router(tags=["hello"])


class GreetingIn(Schema):
    text: str


class GreetingOut(Schema):
    id: UUID
    text: str
    created_at: datetime


@router.get("", response=list[GreetingOut])
def greetings(request: HttpRequest) -> list[Greeting]:
    return list(Greeting.objects.order_by("-created_at")[:20])


@router.post("", response={201: GreetingOut})
def greet(request: HttpRequest, payload: GreetingIn) -> Status[Greeting]:
    text = payload.text.strip()
    if not text or len(text) > 200:
        raise HttpError(400, _("Say something, in at most 200 characters."))
    return Status(201, Greeting.objects.create(text=text))
