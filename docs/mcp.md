# AI assistants (MCP)

shelvd can let an AI assistant read a person's collection through the
[Model Context Protocol](https://modelcontextprotocol.io): "what should I play next",
"something short with a good score", "what haven't I started on the Switch".
The model runs wherever the person uses it (their own subscription); shelvd only
answers its questions, keeps the changes it proposes until the person applies them, and
lets it keep the person's wishlist.
Nothing is sent anywhere by shelvd itself.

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

### Signing in instead of a token (OAuth)

Clients that sign in – Claude (claude.ai, the desktop and mobile apps, Claude Code),
ChatGPT – need only the address `https://<your shelvd>/api/mcp`. They find out the rest
themselves, send the person's browser to shelvd, and the person, signed in to shelvd,
allows or denies it and picks the libraries. What is connected stands under *AI access*
→ *Connected apps*, where it can be disconnected.

- **Which apps may ask** is an admin's decision: the field *Apps that sign in (hosts)* of
  the MCP integration, by default `claude.ai, chatgpt.com`. A client is known by the
  address of its metadata document (a
  [Client ID Metadata Document](https://datatracker.ietf.org/doc/draft-ietf-oauth-client-id-metadata-document/));
  only documents on these hosts count. Empty = tokens only. Nobody can register a client
  with shelvd.
- **Reachability**: claude.ai and ChatGPT connect from their provider's servers, so shelvd
  has to be reachable from the internet over HTTPS (Claude: on port 443). Claude Code
  connects from the person's own machine. Every address shelvd is reached under must be in
  `APP_URLS`.
- **What a client holds**: an access token for an hour and a refresh token that works once
  and for 60 days unused; shelvd keeps only hashes. Disconnecting, removing the host from
  the list, or the person losing their login ends it at once.
- **Behind a reverse proxy**, pass on `/.well-known/oauth-authorization-server` and
  `/.well-known/oauth-protected-resource` like the rest (the app's nginx hands them to
  Django); shelvd names its own address in them from `Host` and `X-Forwarded-Proto`.

Not checked against ChatGPT itself: its metadata document prefers signed requests but
says it can do without, and shelvd takes it at that (clients are public ones, secured by
PKCE).

## What a client can do

Read, propose changes, and keep the wishlist, with the rights of the token's person, through these tools:

| Tool | Answers |
|---|---|
| `search_games` | games of a library by genre, platform, series, mode, perspective, developer, publisher, language, number of players, play status, the person's own rating, length, score, year, and by the copy (region, edition, format, condition, completeness, age rating, when added); sorted or drawn at random, at most 50 at a time (`offset` reads on). With `similar_to`: only games like one of the library's – shared series, franchise, developers, genres, perspective, and which of them –, the closest first, together with every other filter |
| `get_game` | one game: summary, genres, modes, languages, play times, score, the copies and the play status per platform |
| `list_values` | the genres, platforms, series, franchises, modes, perspectives, developers, publishers or play statuses that occur, with counts |
| `list_libraries` | the libraries the token may read |
| `series_overview` | the games of a series or franchise in order of release: owned, missing, play status. Only games shelvd's catalog knows |
| `collection_stats` | the library in figures: play status, platforms, genres, series, decades, own ratings, hours the unplayed games would take |
| `list_upcoming` | the wishlist: what the person wants – a game with all its `platforms` in one entry –, has preordered or bought but not received |
| `play_history` | what the person started, paused, finished or dropped, and when they finished it |
| `my_lists` | the names of the person's own lists, or the games on one |
| `check_titles` | a list of titles (up to 300) against a library in one call: which are owned, on which platforms and from which publisher and edition (optionally only copies on some platforms or from some publishers); where no title is the same, games whose title holds the asked one or is held by it |
| `propose_changes` | nothing yet: it prepares changes for the person to apply, see below |
| `add_to_wishlist` | puts a game on the wishlist, see below |
| `update_wishlist` | changes an entry of the wishlist – with `platform` one of several, which becomes an entry of its own –, see below |

Never given out, whatever the person's role: prices and values, people (owners, borrowers),
places, loans and notes – a search doesn't look at them either, so its hits give nothing
away. For the wishlist that includes shop, price and order date. Play status, ratings,
wishlist and lists are the token's person's own. A token narrowed to some libraries
leaves out entries that belong to another one, and of the play history every game that is
not in its libraries.

### Changing the collection

"Celeste was published by Super Rare Games", "Mario Kart belongs to Robin", "everything on
the Switch is in the living room": `propose_changes` turns this into a proposal and changes
nothing. The answer carries a link (`review_at`) to `/assistant/changes/<id>`, where the
person, signed in to shelvd, sees old and new values, unticks what they don't want, and
applies or discards it. Without the link: *AI proposals* in the user menu lists what is
waiting and what was applied last. A token can't do any of that. In the app's own assistant the same preview
appears below the answer.

- **Fields:** of the game (title, genres, developers, series, franchises, modes,
  perspectives, first release, summary in German and English), of the release (publisher, platform, region,
  edition, title, developers, date, rating, codes, players) and of the copy (owner, place,
  status, format, condition, completeness, title, dates, prices, tags, notes). And the
  person's own: how far they are with a game on a platform they have it on (with the day
  they finished and "100 %"), and their rating of the game – "I finished Hades, 9 out of
  10". Not: covers, barcodes, languages, moving a copy to another release, adding or
  deleting games.
- **Saved views:** "make me a view of my unplayed games under ten hours, best rated
  first" – `view` takes a name, filters (field, comparison, names or a number), a sort
  order, folders and a layout. The person sees what it filters by and how many copies it
  shows right now, and gets it in the sidebar when they apply it; it is theirs alone,
  whatever their role. The model is told neither what the view finds nor whether a person
  or place exists: fields about people, places, loans, money and notes are not taken.
- **Rights:** game and release take an admin (or the creator of an entry not reviewed yet),
  copies an editor of the library. Both are checked when proposing and again when applying.
  Play status and rating are the person's own, so somebody who may only look sets them too.
- **Questions:** a name is found in any spelling ("superraregames") if only one fits. If
  several copies, companies, people or places do, or none does, the tool proposes nothing
  and says what to ask. New companies, people and places are only added with the person's
  consent (`new_names`), and only when the changes are applied.
- **Privacy:** what is recorded about a copy is never told, not even that a proposed value
  is there already. For people and places the tool does tell whether exactly one, several
  or none fits the name the person gave – without that it couldn't ask.
- **Up to date:** the preview is compared with the collection whenever it is shown. If
  something changed between looking and applying, it is shown again instead of overwritten.
  Everything ticked is applied, or nothing. Proposals are dropped after 30 days, when the
  person next proposes something.

### Keeping the wishlist

"I'd like to have Hades for the Switch", "I pre-ordered it at the shop for 40 euros": the
wishlist is changed at once, without a proposal, since it is the person's alone and touches
neither a library nor what the catalog says about a game.

- **Adding** finds the game by its title, in the catalog and – for those who may add games –
  at IGDB, from where it is brought into the catalog as when adding it in the app. If
  several games, platforms or editions fit, nothing is added and the tool gives the options
  to choose from. A game no source knows yet is entered by hand with title and platform,
  and when it comes out if the person said so; unless an admin did, it waits for review.
  The entry belongs to no library.
- **Updating** sets status, shop, price and day of the order, or adds a note below those
  there. None of these is ever told, only the status.
- **Not:** release dates and other game data, removing entries, moving one to the collection.
- Every token and connected app can do this, also those made before these tools existed.

## The assistant in the app

The same tools serve an assistant inside shelvd: a wand in the top bar opens a panel in
which a person asks about the library they are in and gets a short answer with the games
as cards. Here shelvd calls the model itself, so it needs a key:

1. An admin opens **Claude** under *Integrations*, enters an Anthropic API key
   (<https://platform.claude.com/settings/keys>), and switches it on. *Test* sends one
   tiny request.
2. Optional: the model (default `claude-opus-5-5`; any current Claude model id) and how
   many questions each person may ask per day (default 30) – the key is billed by use.
3. Optional: *web searches per question* (default 0 = none). Above 0 the model may search
   the web that often for one question – for news, release dates, what an edition holds –
   with Anthropic's own search, billed per search on top of the tokens, and the answer
   links the pages it rests on. Web search has to be allowed for the key's organization
   in the Claude Console; where it isn't, questions are answered without it.

What leaves the server: the question, the conversation so far, and what the tools return
for it (titles, platforms, genres, play times, scores, the asking person's play status, ratings,
wishlist and the names and games of their lists).
Never prices, people, places, loans or notes. With web searches on, the model's search
queries go to the search as well; it writes them itself, from what it was given, so a
query can name games of the collection. shelvd stores no conversation – it lives in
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
  `sources/registry.py`; `sources/claude.py` is the model for it. Searching the web is
  the source's own affair (`web_searches`): it uses its service's search, yields each
  query as a step and returns the pages found; an answer's links are only ever pages a
  search returned (`chat._sources`).

- The tools live in `backend/apps/assistant/services/tools/` (a file per subject, the list
  `TOOLS` in `__init__.py`), their parameters in `schemas/tools.py`. A new tool = a pydantic input model, a function `(Context, input) -> dict`
  and an entry in `TOOLS`; it appears in `tools/list` and in the
  app's assistant by itself – give it words for the waiting person in `chat._step`. None of them
  changes the collection (only `wishlist.py` writes: the person's own wishlist) – `propose_changes` only stores a `ChangeSet` (`services/changes/`:
  fields, names, preview, apply; a new field is an entry in `FIELDS` and in
  `schemas/changes.NewValues`). Keep them free of private fields, and treat names and parameters as a public interface.
- `services/mcp.py` speaks the protocol (no SDK: shelvd is a WSGI app and needs neither
  streams nor sessions). It answers revision 2026-07-28 (stateless, `server/discover`) and
  the older `initialize` handshake (2025-11-25, 2025-06-18, 2025-03-26) on the same path.
- Requests carrying an `Origin` that isn't one of `CSRF_TRUSTED_ORIGINS` are refused, so a
  web page can't use a token it got hold of from a browser.
- Signing in is [django-oauth-toolkit](https://django-oauth-toolkit.readthedocs.io)'s
  work (codes, tokens, refreshing, the metadata documents, fetching a client's document),
  configured in `settings.OAUTH2_PROVIDER`: the code flow with PKCE (S256) for public
  clients and nothing else. shelvd's own part is small: `services/oauth_clients.py` (whose
  documents count, which redirect addresses), `services/oauth.py` (the person's answer,
  kept as a `Connection` with the libraries picked; whose collection a token opens),
  `api/connections.py` for the app's page `/oauth/authorize`, and `urls.py` with the
  addresses a client calls itself. Tests replace the fetch of a client's document
  (`tests/test_oauth.py`).
