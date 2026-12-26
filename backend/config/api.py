from django.apps import apps
from django.conf import settings
from django.db import DataError
from django.http import HttpRequest, HttpResponse
from django.urls import URLPattern, URLResolver, path
from django.utils.translation import gettext as _
from ninja import NinjaAPI
from ninja.security import django_auth

from apps.accounts.api.account import router as account_router
from apps.accounts.api.auth import router as auth_router
from apps.accounts.api.users import router as users_router
from apps.assistant.api.changes import router as changes_router
from apps.assistant.api.chat import router as chat_router
from apps.assistant.api.connections import router as connections_router
from apps.assistant.api.mcp import router as mcp_router
from apps.assistant.api.tokens import router as assistant_router
from apps.catalog.api.catalog import router as catalog_router
from apps.catalog.api.review import router as review_router
from apps.catalog.api.terms import router as terms_router
from apps.collection.api import routers as collection_routers
from apps.collection.api.drafts import router as drafts_router
from apps.collection.api.editor import router as editor_router
from apps.collection.api.item_lookup import router as item_lookup_router
from apps.core.api.addons import router as addons_router
from apps.core.api.health import router as health_router
from apps.play.api.ratings import router as play_rating_router
from apps.play.api.states import router as play_router
from apps.providers.api.descriptions import router as descriptions_router
from apps.providers.api.facts import router as facts_router
from apps.providers.api.integrations import router as integrations_router
from apps.providers.api.lookup import router as lookup_router
from apps.providers.api.metadata import router as metadata_router
from apps.sharing.api.lists import router as lists_router
from apps.sharing.api.public import router as public_router
from apps.tracking.api.tracking import router as tracking_router

from .addons import mount

api = NinjaAPI(
    title="shelvd API",
    auth=django_auth,  # session auth; enforces CSRF for unsafe methods
    # The schema describes every path, an add-on's too: only in development. The frontend's
    # copy is exported at build time (`just api-types`), not fetched.
    openapi_url="/openapi.json" if settings.DEBUG else None,
    docs_url="/docs" if settings.DEBUG else None,
    urls_namespace="api",
)


@api.exception_handler(DataError)
def unstorable(request: HttpRequest, exc: DataError) -> HttpResponse:
    """What the database can't take – a NUL character in a text, a number out of range –
    is the request's mistake (400), not the server's."""
    return api.create_response(request, {"detail": _("This input can't be processed.")}, status=400)


api.add_router("/health", health_router)
api.add_router("/addons", addons_router)
api.add_router("/auth", auth_router)
api.add_router("/account", account_router)
api.add_router("/users", users_router)
api.add_router("/catalog", catalog_router)
api.add_router("/catalog", review_router)
api.add_router("/catalog", terms_router)
api.add_router("/catalog", facts_router)
api.add_router("/catalog", metadata_router)
api.add_router("/catalog", descriptions_router)
api.add_router("/integrations", integrations_router)
for collection_router in collection_routers:
    api.add_router("/libraries", collection_router)
api.add_router("/items", item_lookup_router)
api.add_router("/drafts", drafts_router)
api.add_router("/editor", editor_router)
api.add_router("/lookup", lookup_router)
api.add_router("/lists", lists_router)
api.add_router("/public", public_router)
# Not "/tracking": content blockers (uBlock, EasyPrivacy …) block such URLs.
api.add_router("/watchlist", tracking_router)
# Before the states' "{work_id}/{platform_id}": "ratings" is no game.
api.add_router("/play/ratings", play_rating_router)
api.add_router("/play", play_router)
api.add_router("/assistant", assistant_router)
api.add_router("/assistant", chat_router)
api.add_router("/assistant", changes_router)
api.add_router("/assistant", connections_router)
# What outside AI clients talk to: its own token auth, no session (apps.assistant).
api.add_router("/mcp", mcp_router)

# Add-ons (backend/addons) bring their own routers: AppConfig.api_routers.
mount(api, apps.get_app_configs())

urlpatterns: list[URLPattern | URLResolver] = [path("api/", api.urls)]
