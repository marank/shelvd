"""Free text becomes structure: a platform's manufacturer is a company, a genre has a name
per language and the other names it goes by (doubles become one), modes, perspectives and
languages are keys, a rating says its age. Saved views that filter by any of it follow."""

from django.db import migrations

from apps.catalog.models.ages import minimum_age
from apps.catalog.vocabulary import (
    GAME_MODES,
    GENRES,
    LANGUAGES,
    PERSPECTIVES,
    key_of,
    keys_of,
    language_keys,
)


def _makers(apps):
    """Each platform's maker as a company; returns {old filter value: new one}."""
    Platform, Company = apps.get_model("catalog", "Platform"), apps.get_model("catalog", "Company")
    moved = {}
    for platform in Platform.objects.exclude(maker_name="").order_by("pk"):
        name = " ".join(platform.maker_name.split())
        if not name:
            continue
        company = Company.objects.filter(name__iexact=name).order_by("name").first()
        company = company or Company.objects.create(name=name)
        platform.manufacturer = company
        platform.save(update_fields=["manufacturer"])
        moved[platform.maker_name] = str(company.pk)
    return moved


def _merge(Work, source, target):
    links = Work.genres.through.objects
    has = set(links.filter(genre_id=target.pk).values_list("work_id", flat=True))
    links.filter(genre_id=source.pk, work_id__in=has).delete()
    links.filter(genre_id=source.pk).update(genre_id=target.pk)
    target.descriptions = {**source.descriptions, **target.descriptions}
    target.external_ids = {**source.external_ids, **target.external_ids}
    if source.image and not target.image:
        target.image, target.image_tone = source.image, source.image_tone
    source.delete()


def _genres(apps):
    """Known genres get their names, doubles become one; returns {old id: new id}."""
    Genre, Work = apps.get_model("catalog", "Genre"), apps.get_model("catalog", "Work")
    moved = {}
    for known in GENRES:
        found = [g for g in Genre.objects.order_by("name") if g.name.casefold() in known.spellings]
        if not found:
            continue
        found.sort(key=lambda g: -g.works.count())
        kept, *doubles = found
        names = {g.name for g in found}
        for double in doubles:
            moved[str(double.pk)] = str(kept.pk)
            _merge(Work, double, kept)
        kept.name = known.en
        kept.names = {"en": known.en, "de": known.de}
        own = {known.en.casefold(), known.de.casefold()}
        spelled = {name.casefold(): name for name in (*names, *known.aliases)}
        kept.aliases = [name for low, name in spelled.items() if low not in own]
        kept.save()
    return moved


def _values(apps):
    Work, Release = apps.get_model("catalog", "Work"), apps.get_model("catalog", "Release")
    for work in Work.objects.only("game_modes", "perspectives", "languages").iterator():
        new = (
            keys_of(GAME_MODES, work.game_modes),
            keys_of(PERSPECTIVES, work.perspectives),
            language_keys(work.languages),
        )
        if new != (work.game_modes, work.perspectives, work.languages):
            work.game_modes, work.perspectives, work.languages = new
            work.save(update_fields=["game_modes", "perspectives", "languages"])
    for rating in set(Release.objects.exclude(age_rating="").values_list("age_rating", flat=True)):
        Release.objects.filter(age_rating=rating).update(minimum_age=minimum_age(rating))


def _follow(condition, moved):
    """One filter ("game.genres=<key>|<key>") with the new keys."""
    for field, translate in moved.items():
        for operator in ("!=", "="):
            start = f"{field}{operator}"
            if condition.startswith(start):
                keys = condition[len(start) :].split("|")
                return start + "|".join(dict.fromkeys(translate(key) for key in keys))
    return condition


def structure(apps, schema_editor):
    makers, genres = _makers(apps), _genres(apps)
    _values(apps)
    moved = {
        "platform.manufacturer": lambda key: makers.get(key, key),
        "game.genres": lambda key: genres.get(key, key),
        "game.modes": lambda key: key_of(GAME_MODES, key),
        "game.perspectives": lambda key: key_of(PERSPECTIVES, key),
        "game.languages": lambda key: key_of(LANGUAGES, key),
    }
    for view in apps.get_model("collection", "Overview").objects.exclude(filters=[]):
        view.filters = [_follow(condition, moved) for condition in view.filters]
        view.save(update_fields=["filters"])
    for proposal in apps.get_model("assistant", "ChangeSet").objects.exclude(view__isnull=True):
        filters = proposal.view.get("filters", [])
        proposal.view = {**proposal.view, "filters": [_follow(one, moved) for one in filters]}
        proposal.save(update_fields=["view"])


class Migration(migrations.Migration):
    dependencies = [
        ("catalog", "0037_columns_for_structured_values"),
        ("collection", "0020_clear_names"),
        ("assistant", "0006_changeset_summaries"),
    ]

    operations = [migrations.RunPython(structure, migrations.RunPython.noop)]
