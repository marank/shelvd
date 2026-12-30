"""A game once more, with its releases but without what is its alone."""

from typing import Any

from apps.catalog.models import Barcode, Release, Work


def test_a_game_with_its_releases(api: Any, stocked: Any) -> None:
    release: Release = stocked["zelda"].release
    work = release.work
    work.external_ids = {"igdb": 1}
    work.summaries = {"en": "A tale."}
    work.save()
    Barcode.objects.create(code="4006381333931", release=release, source="manual")
    made = api.post(f"/catalog/works/{work.pk}/duplicate", {})
    assert made.status_code == 201, made.content
    copy = Work.objects.get(pk=made.json()["id"])
    assert copy.pk != work.pk
    assert copy.title.startswith(work.title)
    assert (copy.summaries, copy.external_ids) == ({"en": "A tale."}, {})
    assert copy.releases.count() == work.releases.count()
    twin = copy.releases.get(platform=release.platform, edition=release.edition)
    assert (twin.region, twin.release_date) == (release.region, release.release_date)
    assert not twin.barcodes.exists()
    assert not twin.items.exists()
    assert release.barcodes.count() == 1


def test_only_for_admins(other_api: Any, stocked: Any) -> None:
    path = f"/catalog/works/{stocked['zelda'].release.work_id}/duplicate"
    assert other_api.post(path, {}).status_code == 403
