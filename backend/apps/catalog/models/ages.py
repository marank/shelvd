"""The age a printed rating says."""

import re

# Ratings in words or letters: ESRB, then CERO.
WORDS = {
    "everyone 10+": 10,
    "everyone": 0,
    "teen": 13,
    "mature 17+": 17,
    "mature": 17,
    "adults only 18+": 18,
    "adults only": 18,
    "early childhood": 3,
}
ESRB = {"E": 0, "E10+": 10, "T": 13, "M": 17, "AO": 18, "EC": 3}
CERO = {"A": 0, "B": 12, "C": 15, "D": 17, "Z": 18}


def minimum_age(rating: str) -> int | None:
    """ "USK 12" → 12, "7+" → 7, "Teen" → 13, "CERO - A" → 0; None for anything unclear."""
    text = " ".join(rating.split())
    system, _, value = text.upper().partition(" ")
    if system in ("CERO", "ESRB"):
        letters = CERO if system == "CERO" else ESRB
        letter = value.strip(" -:")
        if letter in letters:
            return letters[letter]
        text = letter
    word = text.casefold().removeprefix("esrb").strip(" -:")
    if word in WORDS:
        return WORDS[word]
    numbers = re.findall(r"\d+", text)
    age = int(numbers[0]) if len(numbers) == 1 else None
    return age if age is not None and age <= 21 else None
