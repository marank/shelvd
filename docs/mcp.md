# AI assistants (MCP)

shelvd can let an AI assistant read a person's collection through the
[Model Context Protocol](https://modelcontextprotocol.io): "what should I play next",
"something short with a good score", "what haven't I started on the Switch".
The model runs wherever the person uses it (their own subscription); shelvd only
answers its questions. Nothing is sent anywhere by shelvd itself.

## Switching it on

1. An admin switches on **MCP** under *Integrations*. Until then `/api/mcp` answers 404.
2. Each person opens *AI access* in the user menu and makes a token: a name, and
   optionally the libraries it may read (none picked = every library they can see).
   The token is shown once; shelvd keeps only its hash.
3. In the AI client, add the address `https://<your shelvd>/api/mcp` as an MCP server
   (transport "HTTP" / "streamable HTTP") with the header `Authorization: Bearer <token>`.
   For Claude Code:

   ```bash
   claude mcp add --transport http shelvd https://<your shelvd>/api/mcp --header "Authorization: Bearer <token>"
   ```

Clients that insist on OAuth for remote servers can't connect yet: shelvd only takes
static tokens.

## What a client can do

Only read, with the rights of the token's person, through these tools:

| Tool | Answers |
|---|---|
| `search_games` | games of a library by genre, platform, series, mode, perspective, developer, language, number of players, play status, the person's own rating, length, score, year; sorted or drawn at random, at most 50 at a time (`offset` reads on) |
| `get_game` | one game: summary, genres, modes, languages, play times, score, the copies and the play status per platform |
| `list_values` | the genres, platforms, series, franchises, modes, perspectives, developers or play statuses that occur, with counts |
| `list_libraries` | the libraries the token may read |
| `similar_games` | games of the library like one of its games: shared series, franchise, developers, genres, perspective, and which of them |
| `series_overview` | the games of a series or franchise in order of release: owned, missing, play status. Only games shelvd's catalog knows |
| `collection_stats` | the library in figures: play status, platforms, genres, series, decades, own ratings, hours the unplayed games would take |
| `list_upcoming` | what the person watches, has preordered or bought but not received |
| `play_history` | what the person started, paused, finished or dropped, and when they finished it |
| `my_lists` | the names of the person's own lists, or the games on one |

Never given out, whatever the person's role: prices and values, people (owners, borrowers),
places, loans and notes – a search doesn't look at them either, so its hits give nothing
away. For upcoming games that includes shop, price and order date. Play status, ratings,
upcoming games and lists are the token's person's own. A token narrowed to some libraries
leaves out entries that belong to another one, and of the play history every game that is
not in its libraries.

## The assistant in the app

The same tools serve an assistant inside shelvd: a wand in the top bar opens a panel in
which a person asks about the library they are in and gets a short answer with the games
as cards. Here shelvd calls the model itself, so it needs a key:

1. An admin opens **Claude** under *Integrations*, enters an Anthropic API key
   (<https://platform.claude.com/settings/keys>), and switches it on. *Test* sends one
   tiny request.
2. Optional: the model (default `claude-opus-5-5`; any current Claude model id) and how
   many questions each person may ask per day (default 30) – the key is billed by use.

What leaves the server: the question, the conversation so far, and what the tools return
for it (titles, platforms, genres, play times, scores, the asking person's play status, ratings,
upcoming games and the names and games of their lists).
Never prices, people, places, loans or notes. shelvd stores no conversation – it lives in
the browser tab – only a count of questions and tokens per person and day. An answer can
take from a few seconds to a couple of minutes. Meanwhile the request stays open and says
line by line what the assistant is looking up (one JSON object per line, `AskEvent`: any
number of `step`s, then the `answer` or an `error`); the answer's text itself comes in one
piece. That is why the app container runs gunicorn with threads (`GUNICORN_THREADS`) and
nginx passes that path on unbuffered.

## For developers

- `services/chat.py` is the assistant's side: system prompt, the answer's shape (text +
  game ids), cards from our own data, the daily limit. Another provider implements
  `AssistantSource` (`apps/providers/sources/base.py`) and joins `assistant_source()` in
  `sources/registry.py`; `sources/claude.py` is the model for it.

- The tools live in `backend/apps/assistant/services/tools/` (a file per subject, the list
  `TOOLS` in `__init__.py`), their parameters in `schemas/tools.py`. A new tool = a pydantic input model, a function `(Context, input) -> dict`
  and an entry in `TOOLS`; it appears in `tools/list` and in the
  app's assistant by itself – give it words for the waiting person in `chat._step`. Keep them read-only and free
  of private fields, and treat names and parameters as a public interface.
- `services/mcp.py` speaks the protocol (no SDK: shelvd is a WSGI app and needs neither
  streams nor sessions). It answers revision 2026-07-28 (stateless, `server/discover`) and
  the older `initialize` handshake (2025-11-25, 2025-06-18, 2025-03-26) on the same path.
- Requests carrying an `Origin` that isn't one of `CSRF_TRUSTED_ORIGINS` are refused, so a
  web page can't use a token it got hold of from a browser.
