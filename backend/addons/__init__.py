"""Add-ons: optional Django apps that live outside this repository.

Each add-on is a package `addons/<name>/` (git-ignored here, copied in by the add-on's own
build) with an `AppConfig` in `apps.py`. `config/settings.py` installs every package found
here unless ADDONS_ENABLED=false. On a server an add-on comes as a package in ADDONS_DIR
instead (`config/addon_packages.py`, docs/concept-addons.md): its `python/` folder joins this
package's path below, so it is `addons.<name>` either way. An add-on plugs in only through
these seams:

- `AppConfig.api_routers`: `(prefix, "module:router")` pairs added to the API (`config/api.py`);
- `AppConfig.ready()`: `providers.services.integrations.register()` for its integrations,
  `providers.services.scheduler.register()` for periodic jobs and
  `providers.sources.registry.register_testable()` for the integrations' "Test" button.
- `play.services.states.note_played(user, work, platform)`: an add-on that knows play times
  says a person has played a game on a platform – an unplayed game becomes started, a
  status the person set stays.

The public OpenAPI schema (`frontend/openapi.json`) is always exported without add-ons.
"""

from django.conf import settings

# Packages mounted in ADDONS_DIR: importable as addons.<name>, like the ones copied in here.
__path__ += [str(package.python) for package in settings.ADDON_PACKAGES if package.loaded]
