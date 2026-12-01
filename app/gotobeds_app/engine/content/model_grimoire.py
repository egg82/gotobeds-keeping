"""The grimoire's content as frozen values: tags and entries (format and checks: `parse_grimoire.py`)."""

from dataclasses import dataclass

from .model_when import When

HANDS = ("mine", "ebba")
ENTRY_KINDS = ("fact", "guess", "gap")
ABOUT = ("ingredient", "villager")


@dataclass(frozen=True)
class Tag:
    id: str
    name: str


@dataclass(frozen=True)
class Used:
    """Learned the first time making something uses up `ingredient`: what an entry about the ingredient keys on."""
    ingredient: str


@dataclass(frozen=True)
class Made:
    """Learned the first time making `recipe` is committed, whether or not it made anything: what an entry about the
    recipe keys on (a kept input stops it, and that is worth writing down too)."""
    recipe: str


@dataclass(frozen=True)
class Entry:
    id: str
    about: tuple[str, str]
    """(`"ingredient"` or `"villager"`, its id): whose page the entry is on."""
    hand: str
    """`"mine"` (the shopkeeper's) or `"ebba"` (her margins)."""
    kind: str
    """`"fact"`, `"guess"` or `"gap"` (an open question)."""
    text: str
    learned: When | Used | Made | None
    """When it is written; None: on the page from the start."""
    closes: str | None
    """An earlier guess this entry crosses out, or gap it answers."""
    source: str


@dataclass(frozen=True)
class Grimoire:
    tags: tuple[Tag, ...] = ()
    entries: tuple[Entry, ...] = ()


EMPTY_GRIMOIRE = Grimoire()
