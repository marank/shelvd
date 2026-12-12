# Concept: add-ons for the published image

Status: implemented (2026-12-12). How to install one: [operations.md](operations.md#add-ons);
how to write and package one: [development.md](development.md#add-ons) and
[`examples/addon-hello`](../examples/addon-hello).

## Why

An add-on used to exist only copied into a shelvd checkout and compiled into the image.
Whoever ran one couldn't use `ghcr.io/marank/shelvd`: they built their own image and brought
it to the server, for every shelvd update again. The goal:

- the server runs the **published image**, updated with `docker compose pull`;
- an add-on is **one file next to `compose.yml`**, in a folder mounted read-only;
- shelvd still never names an add-on; what they may hook into stays a short list of seams.

Not a goal: installing add-ons from the app, a marketplace, sandboxing. An add-on is code
with every right the app has; only who runs the server installs one.

## What changed for whom

| | Before | Now |
|---|---|---|
| Server | own image with the add-ons built in | published image + `./addons:/addons:ro` |
| Installing | copy in, build, transfer the image | put the add-on's package `<name>.addon` into `./addons/`, restart `app` |
| shelvd update | rebuild and transfer | `docker compose pull && docker compose up -d` |
| Add-on's frontend | imports anything under `@/` | imports shelvd through `@shelvd/addon-kit` only |
| Add-on's backend | package in `backend/addons/` | same package, found in `ADDONS_DIR` |
| Developing an add-on | copied into a checkout | unchanged (source mode, see below) |

## An add-on's package

One file, `addons/<name>.addon`: a zip archive of

```
addon.toml          name, version, what it was built for
python/<name>/      the Django app (apps.py, migrations, compiled .mo files)
web/                the built frontend: index.js, further chunks, style.css
```

```toml
name = "example"
version = "1.2.0"
kit = 1                 # major version of the add-on kit the frontend was built against
shelvd = ">=1.4"        # shelvd versions the backend part was written for
```

Either part may be missing. shelvd doesn't read the archive in place: at start it unpacks
it into `/tmp/shelvd-addons/…/<checksum of the file>/<name>/` – the container's only writable
place besides `/data` – and goes on with that folder. Django then finds translations,
migrations and templates as files, nginx can send the frontend, and an add-on may open its
own files by path. The checksum in the name lets every process of a start (gunicorn,
scheduler, `manage.py`) find the folder the first one made, and gives a replaced file a new
one; folders of files that are gone are removed. An archive is refused (`archive`) when it
is no zip, holds a path leading out of its folder or a link, or unpacks to more than 100 MB
or 5000 files. A folder `addons/<name>/` with the same content – a package somebody unpacked
themselves – works too; the same name twice is a `duplicate`.

`just addon-package <add-on folder>` builds the package from an
add-on's source (`addon.toml`, `backend/<name>/`, `frontend/<name>/`) with a shelvd checkout:
`scripts/package_addon.py` copies the backend part without tests and compiles its
translations, `frontend/addon-kit/vite.config.ts` builds the frontend, and the result is
zipped – the same bytes for the same content.

## Backend

- `ADDONS_DIR` (the image sets `/addons`; unset natively) is searched in addition to
  `backend/addons/`. `addons/__init__.py` adds each loaded package's unpacked `python/` folder to the
  `addons` package's path, so an add-on stays `addons.<name>` with its app label: migrations
  and tables of an add-on that was built in before remain valid.
- `config/addon_packages.discover()` reads each `addon.toml` first. A package is **left out**
  – shelvd starts without it, its tables stay untouched – when the manifest is missing or
  wrong (`manifest`), the archive can't be unpacked (`archive`), its `shelvd` range doesn't include the running version
  (`config/version.py`, raised by release-please; `version`), or the image already contains
  an add-on of that name (`builtin`). Each one is a warning of Django's checks at start
  (`core.W002`).
- The seams are the ones of before: `AppConfig.api_routers`, and in `ready()` integrations,
  scheduler jobs, testable integrations, `catalog.signals.work_merged`. Migrations run at
  start like shelvd's own.
- An add-on can't bring Python dependencies: the container installs nothing at runtime. It
  uses what the image has (Django, Ninja, httpx, cryptography, Pillow …) or vendors pure
  Python code.
- There is **no stable Python API**. Add-ons import `apps.*` as before; the `shelvd` range in
  the manifest is the guard. An add-on that declares a version it doesn't work with can
  still stop the start with an import error: `ADDONS_ENABLED=false` brings shelvd up without
  add-ons.
- `GET /api/addons` (signed in): every package with name, version, kit, `loaded`, `problem`
  and the addresses of its entry module and stylesheet. Admins see the list on the
  integrations page, with the reason for each one left out.

## Frontend

### Loading

The SPA in the image knows no add-on. Once somebody is signed in – at the start (`main.ts`)
or with the first page after signing in (a router guard) – `src/addons/loader.ts` asks
`GET /api/addons` and, for each package with a frontend whose `kit` is this app's
`KIT_VERSION`, imports the entry module and adds its stylesheet as a `<link>`. The module
default-exports the same `Addon` object as a copied-in add-on (routes, sidebar and user-menu
links, figures, game facts, integration flows and links, library imports) plus its
`messages` (`{ de, en }`, merged into i18n; the package build adds them from
`locales/{de,en}.json`). Routes are added with `router.addRoute` and the page asked for is
looked up again; the other seams read the list as before.

Nothing is loaded for a visitor who isn't signed in: add-ons have no public pages, and the
login page doesn't tell which add-ons a server runs. A package built for another kit, or one
that fails to load, is left out; the app itself is never broken by one.

### Serving the files

`GET /api/addons/<name>/web/<path>` checks the session and answers with `X-Accel-Redirect`
into an `internal` nginx location (`/_addons/unpacked/` for the unpacked archives in `/tmp`,
`/_addons/mounted/` for folders in `/addons`); nginx sends the file with the security
headers. Django sets type and cache time: `index.js` and `style.css` are revalidated, every
other file carries a hash in its name and is cached for good. Scripts and styles therefore
come from our origin: the CSP stays as it is. Natively (`DEBUG`) Django sends the file itself.

### The add-on kit

A packaged add-on can't import from shelvd's source. What it may use is the **kit**:
`src/addon-kit/index.ts`, imported as `@shelvd/addon-kit`. It is the public frontend API and
has a major version (`KIT_VERSION` in `src/addon-kit/shared.ts`).

| Part | Contents |
|---|---|
| UI | the components in `components/ui` the app uses itself |
| App components | `EditPage`, `EditSection`, `ConfirmDialog`, `CoverImage`, `PlatformBadge`, `SuggestionList` |
| API | the typed client `api`, `csrfMiddleware` and `unauthorizedMiddleware` for an add-on's own client, `unwrap`, `ApiError`, the types of `api/types` |
| State and data | `useAuthStore`, `useLibraries`, `useLibrary`, `canEdit`, `queryKeys`, `useListbox`, `useWorkSearch` |
| Helpers | `cn`, `firstText` |
| Types | `Addon`, `AddonLink`, `AddonFigure`, `FigureTarget` |

That is what the existing add-ons needed, nothing more. A new need is added to the kit like
a new seam: deliberately, never by exposing a whole folder of features.

Besides the kit, a packaged add-on shares the libraries that only work as one instance
(`SHARED_MODULES`): `vue-router`, `vue-i18n`, `pinia`, `@tanstack/vue-query`, `vue-sonner`,
and of `vue` the names in `VUE_EXPORTS` (what compiled templates call, and the composition
API). All of `vue` would put the parts the app never uses into everybody's first start.
Everything else an add-on imports (icons, `openapi-fetch`) is bundled into its package.

How the compiled code reaches them: before importing a package the loader loads
`src/addon-kit/registry.ts` – its own chunk, fetched only on a server that has a package –
which puts the shared modules into one object on `globalThis`. The package build leaves
these modules out and rewrites their imports to reads from that object
(`frontend/addon-kit/externals.ts`); an import the app doesn't share, an `@/…` import and a
re-export of a shared module fail the build. No import map: it would need an inline script,
which the CSP forbids.

The package's `style.css` holds only the add-on's own Tailwind classes, built against the
app's stylesheet (`@reference`) so it repeats neither reset nor fonts, plus the default
theme variables it uses and the app may not have (`frontend/addon-kit/styles.ts`).

The stylesheet loads after the app's and repeats classes the app has; unscoped, its
`.hidden` would beat the app's `md:flex` on the app's own pages. So the build ties every
rule to the add-on's own elements: Vue's template compiler gives each element and component
of the add-on's templates an attribute (`data-sa-<name>`; on a component it falls through
to the root element, like `class`), and each selector asks for it – `.hidden` becomes
`.hidden:where([data-sa-<name>])`, with unchanged specificity. An add-on can't restyle
shelvd or another add-on, and on its own elements its classes order among themselves as
Tailwind means them to. One limit: a class an add-on hands to a kit component as a prop
other than `class`, which the component puts on an inner element, is styled only if the
app's stylesheet has that class.

### Source mode stays

`src/addons/*/index.ts` is still picked up by the build, and `@shelvd/addon-kit` resolves to
`src/addon-kit/index.ts` inside a checkout. The same add-on source therefore runs both ways:
copied into a checkout with hot reload while working on it (or to build an image that
contains it), packaged for a server. An ESLint rule forbids `@/…` imports in add-ons, so
source mode can't hide a dependency the package wouldn't have. Their tests only ever run in
a checkout and may use the app's test helpers and pages.

## Versions

- **Kit** (`KIT_VERSION`): raised when something in the kit, `SHARED_MODULES` or
  `VUE_EXPORTS` is removed or changes its meaning. Additions don't raise it. Release notes
  name every raise.
- **shelvd** range in the manifest: for the backend part, set by the add-on's author.
- After `docker compose pull` a package built for an older kit is left out until it is
  replaced; its data stays. That is the price of updating shelvd independently, and it is
  visible on the integrations page instead of failing somewhere in the app.

## Docker

- `compose.yml`: `./addons:/addons:ro` on `app`; an empty folder means no add-ons. The
  container stays read-only, unprivileged, without capabilities; unpacking writes only to
  `/tmp`, which is memory there (an add-on is a few hundred kB).
- `docker/app.conf.template`: the `internal` locations for package files.
- A checkout with add-ons copied in still builds an image that contains them (source mode),
  for those who prefer one artefact; a package of the same name is then left out.
- CI packages the sample add-on (`just check-addons`), mounts it into the built image and
  lets `docker/smoke-test` check that its API is there and its files reach a signed-in user
  only (`docker/smoke-addon`).

## What it costs

- The kit is a promise. Renaming or changing a kit export becomes a compatibility decision;
  everything outside the kit stays free to change.
- Two ways an add-on can run (source, package). The sample add-on, the build's checks and
  the ESLint rule keep them from drifting apart.
- Size: the first start grew by about 5 kB (the loader, and the names of the chunks the
  registry needs), the total by about 18 kB (the registry and what of the shared libraries
  the app didn't use itself); the total budget went from 450 to 470 kB for it.

## Decisions on what was open

1. A package that doesn't fit is left out and shown; shelvd starts without it.
2. There is no separate npm package yet: add-ons are built with a shelvd checkout (a release
   tag for a server running that release), the kit's types come from it. Publishing
   `@shelvd/addon-kit` on npm would let add-ons build on their own and changes nothing else.
3. Source mode stays for good: it is how an add-on is developed.
