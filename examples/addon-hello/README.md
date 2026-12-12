# addon-hello

The smallest complete shelvd add-on: one model, one API endpoint, one page with a sidebar
link, texts in German and English. CI packages it and loads it into the built image, so it
always works with the shelvd it sits in. Copy it to start your own; the design is in
[docs/concept-addons.md](../../docs/concept-addons.md).

```
addon.toml              name, version, kit, shelvd
backend/hello/          the Django app addons.hello: apps.py (api_routers), models.py,
                        migrations/, api.py, locale/de (backend texts)
frontend/hello/         index.ts (the Addon: routes, sidebar link), routes.ts, api.ts,
                        views/HelloView.vue, locales/{de,en}.json
```

## Work on it

Copy both parts into a shelvd checkout (both targets are git-ignored there), then develop as
usual with `just dev-backend` and `just dev-frontend`:

```bash
cp -r examples/addon-hello/backend/hello backend/addons/hello
```

```bash
cp -r examples/addon-hello/frontend/hello frontend/src/addons/hello
```

```bash
just migrate
```

## Package it for a server

```bash
just addon-package examples/addon-hello
```

writes `addon-packages/hello.addon`. On the server, put that file into `./addons/` next to
`compose.yml` and restart the app ([docs/operations.md](../../docs/operations.md#add-ons)).

## Rules an add-on follows

- Its frontend imports shelvd through `@shelvd/addon-kit` only, and its own files with
  relative paths; ESLint and the package build refuse anything else under `@/`.
- Tailwind classes go on elements and components in the add-on's own templates (`class`):
  the package's stylesheet applies only there, so it can't restyle shelvd.
- `index.ts` stays small: pages and bigger components behind dynamic imports.
- The backend may import `apps.*`, but brings no Python dependencies of its own: the
  container installs nothing. `shelvd` in `addon.toml` names the versions it was written for.
- Models inherit `apps.core.models.UUIDModel` or `TimeStampedModel`, like shelvd's.
- A bigger add-on generates its API types from the schema instead of writing them by hand as
  `frontend/hello/api.ts` does: export the schema with the add-on copied in
  (`manage.py export_openapi_schema`, `ADDONS_ENABLED=true`) and run `openapi-typescript`.
