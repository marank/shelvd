from typing import Any

from apps.accounts.models import User


def test_preferences_come_with_the_account(other_api: Any, api: Any) -> None:
    assert other_api.get("/auth/me").json()["preferences"]["grid_size"] is None
    saved = {"grid_size": "l", "searches": ["kart", "zelda"]}
    assert other_api.patch("/account/preferences", saved).status_code == 204
    # Another setting leaves the first ones as they are; None takes one back.
    changed = {"folders_open": False, "cover_badges": False, "searches": None}
    assert other_api.patch("/account/preferences", changed).status_code == 204
    kept = other_api.get("/auth/me").json()["preferences"]
    assert (kept["grid_size"], kept["folders_open"], kept["searches"]) == ("l", False, None)
    assert kept["cover_badges"] is False
    # They are nobody else's.
    assert api.get("/auth/me").json()["preferences"]["grid_size"] is None


def test_preferences_are_checked(other_api: Any, other: User) -> None:
    for wrong in ({"grid_size": "xl"}, {"searches": ["x"] * 9}, {"last_view": ["x"]}):
        assert other_api.patch("/account/preferences", wrong).status_code == 422
    huge = {"game_sections": {f"{n:0>300}": True for n in range(400)}}
    assert other_api.patch("/account/preferences", huge).status_code == 400
    assert other_api.get("/auth/me").json()["preferences"]["game_sections"] is None


def test_preferences_need_a_session(anon_api: Any) -> None:
    assert anon_api.patch("/account/preferences", {}).status_code == 401
