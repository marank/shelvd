from django.utils import translation

from apps.core.services.language import reader_language


def test_reader_language() -> None:
    with translation.override("en"):
        assert reader_language() == "en"


def test_the_sites_language_without_translations() -> None:
    with translation.override(None):
        assert reader_language() == "de"
