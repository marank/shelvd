from datetime import datetime
from uuid import UUID

from ninja import Schema

from ..models import Role, ViewerLoans


class LibraryOut(Schema):
    id: UUID
    name: str
    description: str  # in the reader's language, else another
    descriptions: dict[str, str]  # every language's, for editing
    owner: str
    role: str  # owner | editor | viewer — set by the API per request
    item_count: int
    public_token: str | None  # only for the owner
    viewer_loans: ViewerLoans  # what viewers see of loans
    created_at: datetime


class LibraryIn(Schema):
    name: str
    descriptions: dict[str, str] = {}  # by language


class LibraryPatch(Schema):
    name: str | None = None
    # A language left out stays, an empty text removes it.
    descriptions: dict[str, str] | None = None
    viewer_loans: ViewerLoans | None = None


class MemberOut(Schema):
    id: UUID
    username: str
    role: Role


class MemberIn(Schema):
    username: str
    role: Role = Role.VIEWER


class MemberPatch(Schema):
    role: Role
