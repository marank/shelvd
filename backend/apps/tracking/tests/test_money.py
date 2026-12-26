from collections.abc import Callable
from typing import Any

from apps.catalog.models import Platform, Release
from apps.collection.models import Library


def test_an_amount_too_long_to_store_is_refused(
    api: Any, library: Library, make_release: Callable[..., Release], switch: Platform
) -> None:
    game = str(make_release("Celeste", switch).pk)
    items = f"/libraries/{library.pk}/items"
    item = api.post(items, {"release_id": game, "purchase_price": "999999.99"}).json()["id"]
    wish = api.post("/watchlist", {"release_id": game, "price": "999999.99"}).json()["id"]
    for path, field, amount in (
        (f"{items}/{item}", "purchase_price", "1000000"),
        (f"{items}/{item}", "current_value", "100000000"),
        (f"/watchlist/{wish}", "price", "999999.995"),
    ):
        assert api.patch(path, {field: amount}).status_code == 422, field
    # Both lists can still be read.
    assert api.get(items).status_code == 200
    assert api.get("/watchlist").status_code == 200
