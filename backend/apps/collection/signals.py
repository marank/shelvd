"""Signals for code outside the collection that keeps references to copies."""

from django.dispatch import Signal

# A copy now belongs to another release (its box turned out to be another edition or
# region): rows that name the copy together with its release (a list entry) follow.
# Sent with sender=Item and the keyword arguments item and previous (the old release).
item_moved = Signal()
