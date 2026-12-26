"""The tools an AI model has for a person's collection: looking, and proposing changes
the person applies themselves (`propose_changes`) – no tool ever changes the collection.
Only the person's wishlist, which is in no library, is changed at once (`wishlist.py`).

One list for every way in – the MCP endpoint for outside models and the assistant in the
app. A tool takes described parameters (`schemas.tools`), runs as the person with the
libraries it may read (`Context`) and answers with a plain shape of its own, not the API's:
games, not copies; no money, people, places or notes, whatever the person's role. The list
is a public interface: add to it freely, changing or removing breaks clients.
"""

from __future__ import annotations

from typing import Any

from pydantic import ValidationError

from apps.play.models import PlayStatus

from ...schemas import (
    AddToWishlistInput,
    CheckTitlesInput,
    CollectionStatsInput,
    GetGameInput,
    ListUpcomingInput,
    ListValuesInput,
    MyListsInput,
    NoInput,
    PlayHistoryInput,
    ProposeChangesInput,
    SearchGamesInput,
    SeriesOverviewInput,
    UpdateWishlistInput,
)
from .base import Context, Tool, ToolError
from .changes import propose_changes
from .games import check_titles, get_game, search_games
from .overview import collection_stats, series_overview
from .personal import my_lists, play_history
from .values import list_libraries, list_values
from .wishlist import add_to_wishlist, list_upcoming, update_wishlist


def call(ctx: Context, name: str, arguments: dict[str, Any]) -> dict[str, Any]:
    """Run a tool with arguments as a model sent them; `ToolError` says how to ask again."""
    tool = TOOLS.get(name)
    if tool is None:
        raise ToolError(f'There is no tool "{name}".')
    try:
        validated = tool.input.model_validate(arguments)
    except ValidationError as exc:
        problems = "; ".join(
            f"{'.'.join(str(part) for part in problem['loc']) or 'arguments'}: {problem['msg']}"
            for problem in exc.errors()
        )
        raise ToolError(f"Invalid arguments – {problems}") from exc
    return tool.run(ctx, validated)


STATUSES = ", ".join(PlayStatus.values)
TOOLS: dict[str, Tool] = {
    tool.name: tool
    for tool in (
        Tool(
            "search_games",
            "Search the collection",
            "Find games the person owns, by any mix of genre, platform, series, game mode, "
            f"how far they are with it ({STATUSES}), their own rating of it (1–10, where "
            "they gave one), length and critic score – and by the copy on the shelf: its "
            "publisher, region, edition, format, condition, completeness, age rating and "
            "when it was added, which then come along as matching_copies. One result per "
            "game, whatever number of copies or platforms. Use it for questions like what to "
            "play next, something short, or what is still unplayed. With similar_to it finds "
            "games like one of the collection's ('something like …, but shorter') and says "
            "what they share; what a game feels like is not recorded. Only what is in the "
            "collection is found: say so rather than naming games from memory.",
            SearchGamesInput,
            search_games,
        ),
        Tool(
            "get_game",
            "Details of a game",
            "Everything about one game of the collection: what it is about, genres, modes, "
            "how long it takes, its score, the person's copies and how far they are with it "
            "on each platform.",
            GetGameInput,
            get_game,
        ),
        Tool(
            "list_values",
            "List genres, platforms, series …",
            "The genres, platforms, series, franchises, game modes, perspectives, developers "
            "or play statuses that occur in the collection, with the number of games for "
            "each. Call it before filtering by a name you are not sure of.",
            ListValuesInput,
            list_values,
        ),
        Tool(
            "list_libraries",
            "List the libraries",
            "The game libraries this access can read. Only needed when there are several.",
            NoInput,
            list_libraries,
        ),
        Tool(
            "series_overview",
            "A series and its gaps",
            "All games of a series or franchise that shelvd knows, in order of release: which "
            "ones the person owns, which are missing, and how far they are with each. Use it "
            "for 'what am I missing' and 'in what order'.",
            SeriesOverviewInput,
            series_overview,
        ),
        Tool(
            "collection_stats",
            "Figures of the collection",
            "The collection in numbers: games by play status, platform, genre, series and "
            "decade, the person's ratings, and how many hours the unplayed games would take.",
            CollectionStatsInput,
            collection_stats,
        ),
        Tool(
            "list_upcoming",
            "Wishlist and upcoming games",
            "The person's wishlist by release date: games they would like to have (status "
            "watching, out already or not), have preordered, or bought and not received yet. "
            "One entry is a game with all platforms it is wanted for, as long as they come "
            "out at the same time; what is preordered or bought is one platform. "
            "They are not in the collection yet.",
            ListUpcomingInput,
            list_upcoming,
        ),
        Tool(
            "play_history",
            "What was played",
            "What the person has started, paused, finished or dropped on which platform, the "
            "latest finished first, also games they don't own (any more). Use it for 'what "
            "did I finish this year'. It knows no play sessions or hours played.",
            PlayHistoryInput,
            play_history,
        ),
        Tool(
            "my_lists",
            "The person's lists",
            "The lists of games the person made themselves, by name; with a name, the games "
            "on that list in its order. They may hold games that aren't in the collection.",
            MyListsInput,
            my_lists,
        ),
        Tool(
            "check_titles",
            "Check a list of titles",
            "Compare a list of game titles with the collection in one call: for each title "
            "whether the person owns it, on which platforms, each copy's publisher and "
            "edition, and – where no title is the same – games whose title holds it or is "
            "held by it (a subtitle, an edition). For one publisher's releases pass "
            "publishers, so another publisher's edition of the game doesn't count. "
            "Use it whenever the person gives several titles ('which of these do I have', "
            "'what am I missing from this list') instead of one search per title.",
            CheckTitlesInput,
            check_titles,
        ),
        Tool(
            "propose_changes",
            "Propose changes",
            "Prepare changes to games, their releases and the person's copies – or a saved "
            "view of the collection (view) –: 'Celeste was "
            "published by …', 'Mario Kart belongs to Robin', 'everything on the Switch is in "
            "the living room'. Nothing is changed by this: the person sees old and new values "
            "in shelvd and applies them there. Find the games with search_games first and "
            "put everything the person asked for into one call. Never guess: if a name, "
            "game or copy is unclear, this says what to ask the person. Fields of the game "
            "and of a release (publisher, edition, region, platform) apply to everyone and "
            "take an admin; fields of a copy take editing the library. The person's own play "
            "status (per platform) and rating of a game go the same way – 'I finished Hades, "
            "9 out of 10' – and are theirs to set whatever their role. It can't add or "
            "delete games or copies.",
            ProposeChangesInput,
            propose_changes,
            read_only=False,
        ),
        Tool(
            "add_to_wishlist",
            "Add to the wishlist",
            "Put a game on the person's wishlist – 'I'd like to have …', 'I pre-ordered …' –, "
            "at once, without a proposal. Only when they ask for it. It finds the game by its "
            "title, also one that isn't in the collection. If several fit it adds nothing "
            "and gives the options: call again with the choice the person's words settle, "
            "or ask them. Another platform of a game on the list joins its entry. "
            "A game no source knows yet is entered by hand (enter_by_hand): never "
            "refuse one for not being found. One game per call; it says when the game "
            "is there already.",
            AddToWishlistInput,
            add_to_wishlist,
            read_only=False,
        ),
        Tool(
            "update_wishlist",
            "Update the wishlist",
            "Change an entry of the person's wishlist at once: its status ('it's pre-ordered "
            "now', 'I bought it'), shop, price, day of the order, or add a note. Only what "
            "the person says. Find the entry with list_upcoming; of several platforms name the "
            "one that is preordered or bought. What the game itself says, "
            "like its release date, can't be changed here, nor can entries be removed or "
            "moved to the collection: the person does that in shelvd.",
            UpdateWishlistInput,
            update_wishlist,
            read_only=False,
            destructive=True,
        ),
    )
}

__all__ = ["TOOLS", "Context", "Tool", "ToolError", "call"]
