"""The grimoire's content as frozen values: tags and entries (format and checks: `parse_grimoire.py`)."""

from dataclasses import dataclass

from .model_when import When

HANDS = ("mine", "ebba")
ENTRY_KINDS = ("fact", "guess", "gap")
ABOUT = ("ingredient", "villager", "way", "list")
YOURS = "you"
"""The line on Ebba's list that is the shopkeeper's own (`{"list": "you"}`), written in the save's own name."""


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
class Paid:
    """Learned once secret term `term` is paid: its night job taken on that term has concluded (`counter/terms.py`)."""
    term: str


@dataclass(frozen=True)
class Found:
    """Learned the first time the player sees the clue of arranging shelf `shelf` (`counter/clue.py`)."""
    shelf: str


@dataclass(frozen=True)
class Concluded:
    """Learned once diagnosis visit `visit` has a result, served or let go unserved (`State.results`): the entry is that
    case's record on the villager's page, and what it says is read from the result and `Entry.went`."""
    visit: str


@dataclass(frozen=True)
class Met:
    """Learned once `villager` has been met at the counter (`standing/met.py`): what their arrival showed."""
    villager: str


@dataclass(frozen=True)
class Shown:
    """Learned once visit or scene `beat` has reached the counter and gone behind the player (`standing/met.py`,
    `shown`), whatever it came to: what its lines showed."""
    beat: str


Learned = When | Used | Made | Paid | Found | Concluded | Met | Shown
"""What writes an entry."""


@dataclass(frozen=True)
class Entry:
    id: str
    about: tuple[str, str]
    """(`"ingredient"`, `"villager"`, `"way"` or `"list"`, its id): whose page the entry is on. A way's page is a patron's
    way back to Ebba in her notes (`standing/ways.py`), keyed by the patron's id; `"list"` is that patron's name on
    Ebba's list headed "if nobody minded" (`standing/blank_list.py`), or with `YOURS` the shopkeeper's own last
    line on it."""
    hand: str
    """`"mine"` (the shopkeeper's) or `"ebba"` (her margins)."""
    kind: str
    """`"fact"`, `"guess"` or `"gap"` (an open question)."""
    text: str
    learned: Learned | None
    """When it is written; None: on the page from the start."""
    closes: str | None
    """An earlier guess this entry crosses out, or gap it answers."""
    source: str
    finishes: bool = False
    """On a way's page: writing this entry finishes the way."""
    counts_when_learned: bool = False
    """On a way's page: the entry is no piece of it, neither a blank line nor in its count, until it is written (a piece
    only one route can write must not hold the page short for good)."""
    went: tuple[tuple[str, str], ...] = ()
    """A case record's (outcome id, how it went) for each outcome its visit can conclude with, in data order; empty on
    any other entry. A case record's `text` is what was asked."""


@dataclass(frozen=True)
class RecordWords:
    """The words every case record shares, in the shopkeeper's hand: `found` set before the condition named,
    `real_trouble` for a case that met the real problem, `not_seen_to` for one never seen to, `let_go` for an ordinary
    customer's promise let go (`"let_go"`). A wrong answer names the
    rows it misread in `misread_one` (one plain row), `misread_ring` (one row a keeping shows) or `misread_two` (two
    rows), each a template over its `MISREAD_FIELDS`; `yes` and `no` are the words a row's truth and a condition's mark
    are written in, as the table's cells show them."""
    found: str
    real_trouble: str
    not_seen_to: str
    let_go: str
    yes: str
    no: str
    misread_one: str
    misread_two: str
    misread_ring: str


MISREAD_FIELDS: dict[str, frozenset[str]] = {
    "misread_one": frozenset({"row", "truth", "condition", "has"}),
    "misread_two": frozenset({"row1", "truth1", "row2", "truth2", "condition"}),
    "misread_ring": frozenset({"row", "truth", "ring", "condition", "has"}),
}


@dataclass(frozen=True)
class Grimoire:
    tags: tuple[Tag, ...] = ()
    entries: tuple[Entry, ...] = ()
    record: RecordWords | None = None
    """None when the grimoire has no case records."""


EMPTY_GRIMOIRE = Grimoire()
