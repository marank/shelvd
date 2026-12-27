from uuid import uuid4

from apps.accounts.models import User
from apps.assistant.schemas import AttachedGame, MessageIn
from apps.assistant.services.chat import SYSTEM, _turns
from apps.collection.models import Item, Library


def said(library: Library, user: User, **attached: object) -> str:
    message = MessageIn(role="user", text="It is sealed", attached=AttachedGame(**attached))  # type: ignore[arg-type]
    return _turns([message], user, library)[0].text


def test_the_open_game_is_named_from_our_own_data(
    user: User, library: Library, stocked: dict[str, Item]
) -> None:
    item = stocked["mk8"]
    item.title_override = "Mario Kart, signed"
    item.notes, item.purchase_price = "from the attic", 40
    item.save()
    work = item.release.work
    game = f"{work.title} (game id {work.pk})"
    platform = item.release.platform.name
    assert said(library, user, kind="work", id=work.pk) == f"It is sealed\n\n[Attached: {game}]"
    assert said(library, user, kind="release", id=item.release_id).endswith(
        f"[Attached: {game} on {platform}]"
    )
    assert said(library, user, kind="item", id=item.pk).endswith(
        f"[Attached: Mario Kart, signed (game id {work.pk}) on {platform}, "
        f"this copy: copy_id {item.pk}]"
    )
    assert "[Attached: …]" in SYSTEM


def test_a_copy_elsewhere_or_a_game_gone_is_left_out(
    user: User, library: Library, stocked: dict[str, Item]
) -> None:
    other = Library.objects.create(name="Other", owner=User.objects.create_user("robin"))
    foreign = Item.objects.create(library=other, release=stocked["mk8"].release)
    for kind, pk in (("item", foreign.pk), ("work", uuid4()), ("release", uuid4())):
        assert said(library, user, kind=kind, id=pk) == "It is sealed"
