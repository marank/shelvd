import json
from typing import Any

from django.db import transaction
from django.utils.translation import gettext as _

from ..models import Preferences, User
from .accounts import AccountError

# Far more than anybody folds in; keeps an account from being used as a store.
MAX_SIZE = 100_000


@transaction.atomic
def save_preferences(user: User, changes: dict[str, Any]) -> None:
    """Keeps what changed; two devices changing different settings don't undo each other."""
    Preferences.objects.get_or_create(user=user)
    entry = Preferences.objects.select_for_update().get(user=user)
    values = {**entry.values, **changes}
    if len(json.dumps(values)) > MAX_SIZE:
        raise AccountError(_("That is too much to keep."))
    entry.values = values
    entry.save(update_fields=["values", "updated_at"])
