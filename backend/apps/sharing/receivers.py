"""List entries follow a copy that turns out to be another release."""

from typing import Any

from django.dispatch import receiver

from apps.collection.models import Item
from apps.collection.signals import item_moved

from .models import ListEntry


@receiver(item_moved)
def follow_moved_item(sender: Any, item: Item, **_: Any) -> None:
    """An entry names a copy and that copy's release: it moves along. Where the list
    already has the new release, the entry stays and only lets go of the copy."""
    for entry in ListEntry.objects.filter(item=item).exclude(release_id=item.release_id):
        taken = ListEntry.objects.filter(
            custom_list_id=entry.custom_list_id, release_id=item.release_id
        ).exists()
        if taken:
            entry.item = None
        else:
            entry.release_id = item.release_id
        entry.save(update_fields=["item", "release", "updated_at"])
