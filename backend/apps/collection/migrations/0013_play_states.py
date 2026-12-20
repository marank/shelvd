"""A copy's play status becomes a play state of the library's owner (apps.play): theirs,
for the game on that platform. Saved views follow: `copy.progress` is `play.status` now."""

import re

from django.db import migrations

STATUS = {
    "playing": "started",
    "finished": "finished",
    "completed": "finished",
    "abandoned": "dropped",
}
RANK = {"dropped": 1, "paused": 2, "started": 3, "finished": 4}
OLD, NEW = "copy.progress", "play.status"
CONDITION = re.compile(r"^copy\.progress(!=|=)(.*)$", re.DOTALL)


def _condition(text):
    """ "copy.progress=playing|completed" → "play.status=started|finished"."""
    match = CONDITION.match(text)
    if not match:
        return NEW + text[len(OLD) :] if text.startswith(OLD) else text
    values = dict.fromkeys(STATUS.get(v, v) for v in match.group(2).split("|"))
    return f"{NEW}{match.group(1)}{'|'.join(values)}"


def _sort(spec):
    parts = [(part.startswith("-"), part.lstrip("-")) for part in spec.split(",") if part]
    return ",".join(("-" if desc else "") + (NEW if key == OLD else key) for desc, key in parts)


def to_play_states(apps, schema_editor):
    Item = apps.get_model("collection", "Item")
    PlayState = apps.get_model("play", "PlayState")
    found = {}
    items = Item.objects.exclude(play_status__in=["", "unplayed"])
    for item in items.select_related("library", "release").order_by("created_at"):
        key = (item.library.owner_id, item.release.work_id, item.release.platform_id)
        status, completed = STATUS[item.play_status], item.play_status == "completed"
        known = found.get(key)
        # Several copies of a game on a platform: the one that is furthest along counts.
        if known is None or RANK[status] > RANK[known[0]]:
            found[key] = (status, completed)
        elif status == known[0] and completed:
            found[key] = (status, True)
    for (user_id, work_id, platform_id), (status, completed) in found.items():
        PlayState.objects.get_or_create(
            user_id=user_id,
            work_id=work_id,
            platform_id=platform_id,
            defaults={"status": status, "completed": completed, "manual": True},
        )

    Overview = apps.get_model("collection", "Overview")
    for o in Overview.objects.all():
        o.group_by = [NEW if k == OLD else k for k in o.group_by]
        o.filters = [_condition(c) for c in o.filters]
        o.sort = _sort(o.sort)
        o.fields = {p: [NEW if k == OLD else k for k in keys] for p, keys in o.fields.items()}
        if o.section == OLD:
            o.section = NEW
        o.save(update_fields=["group_by", "filters", "sort", "fields", "section"])


class Migration(migrations.Migration):
    dependencies = [
        ("collection", "0012_viewer_loans"),
        ("play", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(to_play_states, migrations.RunPython.noop),
        migrations.RemoveField(model_name="item", name="play_status"),
    ]
