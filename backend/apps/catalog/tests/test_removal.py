"""Games and releases can be deleted while nobody has anything tied to them."""

from typing import Any

from apps.catalog.models import Release, Work
from apps.play.models import WorkRating
from apps.sharing.models import CustomList, ListEntry
from apps.tracking.models import WishlistEntry


def test_a_release_only_without_what_people_keep(
    api: Any, other_api: Any, other: Any, stocked: Any
) -> None:
    owned: Release = stocked["zelda"].release
    spare = Release.objects.create(work=owned.work, platform=owned.platform, edition="Spare")
    path = f"/catalog/releases/{spare.pk}"
    assert other_api.delete(path).status_code == 403
    assert other_api.get(f"{path}/uses").status_code == 403

    assert api.get(f"/catalog/releases/{owned.pk}/uses").json()["copies"] == 1
    assert api.delete(f"/catalog/releases/{owned.pk}").status_code == 409

    wish = WishlistEntry.objects.create(user=other, release=spare)
    entry = ListEntry.objects.create(
        custom_list=CustomList.objects.create(owner=other, name="Favourites"), release=spare
    )
    uses = api.get(f"{path}/uses").json()
    assert (uses["copies"], uses["wishes"], uses["list_entries"]) == (0, 1, 1)
    assert api.delete(path).status_code == 409
    wish.delete()
    entry.delete()
    assert api.delete(path).status_code == 204
    assert not Release.objects.filter(pk=spare.pk).exists()


def test_a_game_goes_with_its_releases(
    api: Any, other_api: Any, other: Any, make_release: Any, switch: Any
) -> None:
    release = make_release("Example Quest", switch)
    path = f"/catalog/works/{release.work_id}"
    assert other_api.delete(path).status_code == 403
    # The only release goes with its game, not alone.
    assert api.get(f"/catalog/releases/{release.pk}/uses").json()["last_release"]
    assert api.delete(f"/catalog/releases/{release.pk}").status_code == 409

    rating = WorkRating.objects.create(user=other, work=release.work, rating=8)
    assert api.get(f"{path}/uses").json()["plays"] == 1
    assert api.delete(path).status_code == 409
    rating.delete()
    assert api.delete(path).status_code == 204
    assert not Work.objects.filter(pk=release.work_id).exists()
    assert not Release.objects.filter(pk=release.pk).exists()


def test_not_while_there_are_copies(api: Any, stocked: Any) -> None:
    path = f"/catalog/works/{stocked['zelda'].release.work_id}"
    assert api.get(f"{path}/uses").json()["copies"] == 1
    assert api.delete(path).status_code == 409
