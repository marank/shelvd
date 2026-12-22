from datetime import datetime
from uuid import UUID

from ninja import Schema

from ..models import AccessToken


class LibraryRef(Schema):
    id: UUID
    name: str


class TokenOut(Schema):
    id: UUID
    name: str
    hint: str  # the token's last characters
    libraries: list[LibraryRef]  # none = every library you can see
    created_at: datetime
    last_used_at: datetime | None

    @staticmethod
    def resolve_libraries(obj: AccessToken) -> list[object]:
        return list(obj.libraries.all())


class TokensOut(Schema):
    enabled: bool  # an admin has opened the MCP endpoint
    sign_in: bool  # … and lets clients sign in (OAuth) instead of taking a token
    tokens: list[TokenOut]


class TokenIn(Schema):
    name: str
    library_ids: list[UUID] = []


class TokenCreatedOut(Schema):
    token: TokenOut
    secret: str  # shown this once
