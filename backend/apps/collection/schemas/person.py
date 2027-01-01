from uuid import UUID

from ninja import Schema


class AccountRef(Schema):
    id: UUID
    username: str


class PersonOut(Schema):
    id: UUID
    name: str
    email: str
    notes: str
    open_loans: int = 0
    account: AccountRef | None = None  # who signs in as this person


class PersonRef(Schema):
    id: UUID
    name: str


class PersonIn(Schema):
    name: str
    email: str = ""
    notes: str = ""
    user_id: UUID | None = None  # a member of the library


class PersonPatch(Schema):
    name: str | None = None
    email: str | None = None
    notes: str | None = None
    user_id: UUID | None = None  # null: no account
