from datetime import datetime
from uuid import UUID

from ninja import Schema

from ..models import Connection
from ..services import oauth_clients
from .tokens import LibraryRef


class ClientOut(Schema):
    """Who asks to be let in – as the client's own document says, so the host counts."""

    name: str
    host: str  # where its document lies: the part nobody else can claim
    redirect_host: str  # where the person's browser is sent afterwards
    local: bool  # … which is a program on the person's own computer


class ConnectOut(Schema):
    """The page that asks the person: a client to decide about, or – when the request
    can't be granted, which the client has to hear – only where to send the browser."""

    client: ClientOut | None = None
    library_ids: list[UUID] = []  # what they picked for this client before
    redirect: str | None = None


class ConnectIn(Schema):
    allow: bool
    library_ids: list[UUID] = []


class RedirectOut(Schema):
    redirect: str


class ConnectionOut(Schema):
    id: UUID
    name: str
    host: str
    libraries: list[LibraryRef]  # none = every library you can see
    created_at: datetime
    last_used_at: datetime | None

    @staticmethod
    def resolve_name(obj: Connection) -> str:
        return str(obj.application.name or oauth_clients.host_of(obj.application.client_id))

    @staticmethod
    def resolve_host(obj: Connection) -> str:
        return oauth_clients.host_of(obj.application.client_id)

    @staticmethod
    def resolve_libraries(obj: Connection) -> list[object]:
        return list(obj.libraries.all())
