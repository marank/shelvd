"""Changes an AI model proposes and a person applies.

The tool `propose_changes` (`services.tools.changes`) turns what a model asked for into a
stored `ChangeSet` – or says what is unclear, so the model can ask the person. `preview`
compares it with what is there now, `apply` carries it out through the editor's own
service, with the rights of the person who clicks.
"""

from .apply import apply, discard
from .looks import dressed
from .overview import Summary, count_open, overview
from .preview import Preview, find, preview

__all__ = [
    "Preview",
    "Summary",
    "apply",
    "count_open",
    "discard",
    "dressed",
    "find",
    "overview",
    "preview",
]
