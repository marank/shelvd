"""Which saved views of a library a person sees: their own, and those shared with them."""

from __future__ import annotations

from uuid import UUID

from django.utils.translation import gettext as _
from ninja.errors import HttpError

from apps.accounts.models import User

from ..models import Layout, Library, LibraryMember, Role, SavedView
from ..schemas import OverviewOut
from ..selectors.conditions import parse_conditions
from .visibility import Visibility, allowed, allowed_sort, hidden_fields, visibility

VIEWER = Visibility(full=False, loans="status")


def _for_viewers(overview: SavedView) -> bool:
    """Without a filter viewers may not use, the view would show them other copies."""
    fields = {condition.field for condition in parse_conditions(overview.filters)}
    return not fields & hidden_fields(VIEWER)


def _sharing(library: Library) -> set[UUID]:
    """Who may share views: the owner and the editors."""
    editors = LibraryMember.objects.filter(library=library, role=Role.EDITOR)
    return {library.owner_id, *editors.values_list("user_id", flat=True)}


def _as_shown(overview: SavedView, user: User, seen: Visibility) -> OverviewOut:
    """One's own as it is; a shared one without what the person may not see."""
    mine = overview.user_id == user.pk
    if mine:
        seen = Visibility(full=True, loans="all")
    return OverviewOut(
        id=overview.pk,
        name=overview.name,
        group_by=allowed(overview.group_by, seen),
        section="".join(allowed([overview.section], seen)),
        filters=overview.filters,
        match="any" if overview.match == "any" else "all",
        fields=overview.fields,
        sort=overview.sort if seen.full else allowed_sort(overview.sort, seen),
        layout=Layout(overview.layout),
        show_folders=overview.show_folders,
        position=overview.position,
        mine=mine,
        owner=overview.user.get_username(),
        shared=overview.shared,
        hidden=False,
        for_viewers=_for_viewers(overview),
    )


def visible_overviews(library: Library, user: User) -> list[OverviewOut]:
    """The person's own first, then the shared ones. What somebody shared counts as long as
    they may share, that is while they own or edit the library."""
    seen = visibility(library, user)
    sharing = _sharing(library)
    hidden = set(
        SavedView.objects.filter(library=library, hidden_by=user).values_list("pk", flat=True)
    )
    found: list[OverviewOut] = []
    rows = SavedView.objects.filter(library=library).select_related("user")
    for overview in rows.order_by("position", "name", "pk"):
        shown = _as_shown(overview, user, seen)
        shown.shared = overview.shared and overview.user_id in sharing
        shown.hidden = overview.pk in hidden
        if shown.mine or (shown.shared and (seen.full or shown.for_viewers)):
            found.append(shown)
    return sorted(found, key=lambda view: not view.mine)


def visible_overview(library: Library, user: User, overview_id: UUID) -> OverviewOut:
    for overview in visible_overviews(library, user):
        if overview.id == overview_id:
            return overview
    raise HttpError(404, _("View not found."))
