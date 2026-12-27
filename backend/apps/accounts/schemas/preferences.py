from typing import Annotated, Literal

from ninja import Schema
from pydantic import Field

Text = Annotated[str, Field(max_length=300)]
Tiles = Literal["table", "tiles"]


class PreferencesValues(Schema):
    """Every setting a person's account keeps; None = as the app has it."""

    # What was searched last, newest first.
    searches: Annotated[list[Text], Field(max_length=8)] | None = None
    grid_size: Literal["s", "m", "l"] | None = None
    # The size of the covers in the list layout.
    list_size: Literal["s", "m", "l"] | None = None
    # The platform's badge on the covers of the grid.
    cover_badges: bool | None = None
    platform_layout: Tiles | None = None
    term_layout: Tiles | None = None
    term_sort: Literal["name", "uses"] | None = None
    # The library opened last, and the view opened last in each (library id → view id).
    library: Text | None = None
    last_view: dict[Text, Text] | None = None
    # Folded-in section headings of the item list ("library|field" → group keys).
    collapsed: dict[Text, list[Text]] | None = None
    folders_open: bool | None = None
    # Sections of the game page opened or closed by hand ("<focus>.<section>" → open).
    game_sections: dict[Text, bool] | None = None
