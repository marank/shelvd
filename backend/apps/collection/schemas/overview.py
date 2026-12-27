from typing import Literal
from uuid import UUID

from ninja import Schema

from ..models import Layout


class OverviewOut(Schema):
    id: UUID
    name: str
    group_by: list[str]
    section: str
    filters: list[str]
    match: Literal["all", "any"]
    fields: dict[str, list[str]]
    sort: str
    layout: Layout
    show_folders: bool
    position: int
    # The asking person's own; else it is one that `owner` shares.
    mine: bool
    owner: str
    shared: bool
    # A shared one the asking person doesn't want to see.
    hidden: bool
    # Whether viewers get it: not if it filters by what they may not see.
    for_viewers: bool


class OverviewIn(Schema):
    name: str
    group_by: list[str] = []
    section: str = ""
    filters: list[str] = []
    match: Literal["all", "any"] = "all"
    fields: dict[str, list[str]] = {}
    sort: str = "game.title"
    layout: Layout = Layout.GRID
    show_folders: bool = True
    position: int = 0
    shared: bool = False


class OverviewPatch(Schema):
    name: str | None = None
    group_by: list[str] | None = None
    section: str | None = None
    filters: list[str] | None = None
    match: Literal["all", "any"] | None = None
    fields: dict[str, list[str]] | None = None
    sort: str | None = None
    layout: Layout | None = None
    show_folders: bool | None = None
    position: int | None = None
    shared: bool | None = None


class OverviewHidden(Schema):
    hidden: bool
