# Running shelvd

How to run shelvd with Docker once the [quick start](../README.md#quick-start-with-docker) is
done. Every setting is explained in [`.env.example`](../.env.example).

## Image and updates

CI publishes `ghcr.io/marank/shelvd` for amd64 and arm64: `latest` from `main`, `sha-<commit>`
for every build and `1.2.3`, `1.2`, `1` for releases. `APP_IMAGE` in `.env` pins a version.
Each image carries a provenance attestation:

```bash
gh attestation verify oci://ghcr.io/marank/shelvd:latest --owner marank
```

Update with `docker compose pull && docker compose up -d`; the container runs Django's deploy
checks, the migrations and `ensure_admin` before it serves.

## Container

The app container runs read-only, without capabilities, as an unprivileged user; only `/data`
(covers, uploads) and `/tmp` are writable. supervisord runs gunicorn, nginx and the scheduler
(periodic jobs of the integrations, e.g. refreshing play times). `/admin` is closed unless
`ADMIN_ENABLED=true`.

Behind a TLS proxy: `APP_URLS=https://…` and `TRUSTED_PROXIES` set to the proxy's address –
the proxy itself, not a whole Docker network: a client connecting from a trusted address may
name any address as its own and so gets around the sign-in limit. Keep the port away from
everybody else: `APP_BIND=127.0.0.1` for a proxy on the same host (Docker publishes ports
past ufw/firewalld), no published port at all for a proxy in shelvd's Docker network.
Redirects from http and HSTS are the proxy's job; shelvd sets neither.

Passwords need eight characters, must not be only digits and not resemble the user name;
there is no list of common passwords to pass. Everybody changes their own under *Account* in
the user menu; admins add people, lock accounts and set a new password under *Users*. No
mail is sent, so a forgotten password is an admin's to set. If no admin can sign in:

```bash
docker compose exec app python manage.py set_password admin
```

## First start and integrations

`ensure_admin` creates the first admin from `ADMIN_USERNAME` / `ADMIN_PASSWORD` (user names
are case-insensitive). As soon as there is an admin, whatever their name, both are ignored:
changing them in `.env` changes no account, and `ADMIN_PASSWORD` can be emptied.

External services (IGDB, OpenCritic, TheGamesDB, ScreenScraper) are set up by an admin in the app under **Integrations**; all are off at first.
Their keys are stored encrypted with a key derived from `SECRET_KEY` – change `SECRET_KEY` and
they have to be entered again. Without IGDB everything but the online search works; games can
then be entered by hand.

`manage.py match_metadata` matches every game against IGDB: without `--apply` only as a dry
run with a report; it takes over only what is missing or plainly wrong, never pictures
(see [data-sources.md](data-sources.md)).

## Add-ons

An add-on is an optional feature from a repository of its own. On a server it is a
**package**: one file `<name>.addon` in `./addons` next to `compose.yml`, which the app
container mounts read-only at `/addons`. The image stays the published one.

```
compose.yml
.env
addons/
  <name>.addon
```

- **Install or update:** put the file into `./addons/` (replace the old one), then
  `docker compose restart app`. Its migrations run at start, like shelvd's.
- **Remove:** delete the file and restart. Its tables stay in the database.
- The file is a zip archive (manifest, backend part, built frontend). shelvd unpacks it into
  the container's `/tmp` at every start; nothing is written next to it.
- **Which ones run:** admins see every package under **Integrations**. A package that doesn't
  fit this shelvd version – written for other versions, its frontend built for another
  add-on kit, or a damaged file – is left out and named there with the reason; the container's log has the
  same as a warning at start. shelvd runs without it until the package is replaced.
- After `docker compose pull`, look there once: an update can leave a package out.
- `ADDONS_ENABLED=false` starts shelvd without any add-on, e.g. when one stops it from
  starting.

An add-on's code runs with every right shelvd has. Install only packages you trust, and only
as the person who runs the server: nothing can be installed from the app. Packages are built
from an add-on's source with `just addon-package` ([development.md](development.md#add-ons)).

## Backups

The `backup` service writes a `pg_dump` into the `backups` volume every night (`BACKUP_TIME`,
default 02:30) and keeps `BACKUP_KEEP_DAYS` days. Covers live in the `app-data` volume
(`/data/media`) and are not in the dump – back up both volumes.

```bash
docker compose exec backup sh /backup.sh now
```

```bash
docker compose cp backup:/var/lib/postgresql/backups ./backups
```

Restore (into an empty database):

```bash
docker compose exec -T backup sh -c 'pg_restore --clean --if-exists -d "$PGDATABASE"' < backups/<file>.dump
```

Dumps on the same host don't protect against losing the host – copy them away regularly.

## Source code (AGPL)

shelvd links its source on the login page, on public pages and in the user menu (AGPL § 13).
Running a modified version? Point `SOURCE_URL` in `frontend/src/lib/source.ts` at your code.
Add-ons you run are part of what your users use: the AGPL asks you to offer their source too.
