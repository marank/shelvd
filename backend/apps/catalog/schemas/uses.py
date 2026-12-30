from ninja import Schema


class UsesOut(Schema):
    """What is tied to a game or release and keeps it from being deleted."""

    copies: int = 0
    wishes: int = 0
    list_entries: int = 0
    plays: int = 0
    others: int = 0
    last_release: bool = False  # the game's only one: the game would be left without any

    @property
    def used(self) -> int:
        return self.copies + self.wishes + self.list_entries + self.plays + self.others
