"""The ring case, its guide and the player's plan, as frozen values. Everything the rules act on is an id or a `kind`;
`name`, `rule` and the guide's lines are display words and nothing matches on them (docs/decisions/principles.md,
"Behaviour keys on fields, never on words")."""
from collections.abc import Mapping
from dataclasses import dataclass
from types import MappingProxyType
from typing import Literal

Kind = Literal["name", "hold", "free", "root", "lead"]
KINDS: tuple[str, ...] = ("name", "hold", "free", "root", "lead")
ACTORS: tuple[str, ...] = ("hold", "free", "root")
"""The kinds that act on what the charms beside them name."""

Verdict = Literal["fast", "asked", "unheld", "freed"]
HOLDING: tuple[str, ...] = ("fast", "asked")
"""The verdicts in which the goal is held; only these can be a case's `holds`."""
SUBJECT_KINDS: tuple[str, ...] = ("harm", "villager", "animal", "thing")
"""What a subject is. A daylight knot's goal is only ever a harm (docs/decisions/workings.md, "Every working has an
everyday form at the counter")."""


def freeze[K, V](m: Mapping[K, V]) -> Mapping[K, V]:
    return MappingProxyType(dict(m))


@dataclass(frozen=True)
class Subject:
    """Someone or something a charm can name."""
    id: str
    name: str
    kind: str = "thing"
    """One of `SUBJECT_KINDS`; "thing" when the case does not say."""


@dataclass(frozen=True)
class Charm:
    """One charm. `kind`: `name` names `names` (a subject id) to the charms beside it, and with `asks` it asks that
    subject first, so a hold made through it is one the subject can undo; `hold`, `free` and `root` act on whatever the
    live charms beside them name; `lead` silences every non-lead charm beside it. `names` is set only for `name`,
    `asks` is false for every other kind. `rule` is the charm's one shown line."""
    id: str
    name: str
    kind: Kind
    names: str | None
    asks: bool
    rule: str


@dataclass(frozen=True)
class Place:
    """A guide action: thread `charm` at place `at`."""
    charm: str
    at: int


@dataclass(frozen=True)
class Commit:
    """A guide action: tie the cord off."""


@dataclass(frozen=True)
class Piece:
    """A piece a guide step is about: `kind` is `charm` or `subject`."""
    kind: Literal["charm", "subject"]
    id: str


@dataclass(frozen=True)
class Step:
    """One guided step: `act` is the only action allowed while it is current; `lights` the pieces it is about; `do`
    says what to do and `why` names the rule that makes it necessary."""
    act: Place | Commit
    lights: tuple[Piece, ...]
    do: str
    why: str


@dataclass(frozen=True)
class Guide:
    """A guided First: its steps in order, the last of them the only `Commit`, and the one line it ends on."""
    steps: tuple[Step, ...]
    done: str


@dataclass(frozen=True)
class Side:
    """A side effect the keeping may win with: another subject the asker loves, held by the same ring (docs/decisions/
    workings.md, "A working may win with a side effect"). `holds[verdict]` is the authored `outcome` id of a ring that
    holds the goal with that verdict and holds `subject` too; its keys are the case's `holds` keys."""
    subject: str
    holds: Mapping[str, str]

    def __post_init__(self) -> None:
        object.__setattr__(self, "holds", freeze(self.holds))


@dataclass(frozen=True)
class Case:
    """One keeping to thread. `places` round the cord, filled from `charms` one to a place (a case may offer more
    charms than places). `goal` is the subject the keeping is for. `holds[verdict]` is the authored `outcome` id of a
    ring whose goal reading is that verdict (only `fast` and `asked` can appear); a ring with any other verdict does
    not hold. What tying it off costs the worker is the engine's (Costs), never the case's. Build with
    `case_from_data`."""
    id: str
    places: int
    charms: tuple[Charm, ...]
    subjects: tuple[Subject, ...]
    goal: str
    holds: Mapping[str, str]
    guide: Guide | None
    thread: str | None = None
    """The colour of the thread a daylight knot is drawn in, `#rrggbb`; None for the page's own thread."""
    open: bool = False
    """The cord is an open thread with two loose ends, so the first and last places are not neighbours (a daylight
    knot, set by the content); false for the keeping's closed ring."""
    side: Side | None = None
    """The side effect a ring may also win with; None for a case with none."""
    goal_line: str | None = None
    """The goal line the page shows over the ring, where the line it builds from `goal` would mislead; None otherwise."""
    rooted: Mapping[str, str] = freeze({})
    """`rooted[verdict]` is the authored `outcome` id of a ring that holds the goal with that verdict and roots it too
    (`SubjectReading.rooted`); `holds[verdict]` is then the loose tie's. Its keys are some of `holds`' keys; a verdict
    not here records `holds`' one outcome however the goal is rooted."""

    def __post_init__(self) -> None:
        object.__setattr__(self, "holds", freeze(self.holds))
        object.__setattr__(self, "rooted", freeze(self.rooted))

    @property
    def outcomes(self) -> tuple[str, ...]:
        """Every `outcome` id a held ring can give: `holds`', the rooted ties', then the side's."""
        return (*self.holds.values(), *self.rooted.values(), *(() if self.side is None else self.side.holds.values()))

    def charm(self, charm_id: str) -> Charm:
        return next(c for c in self.charms if c.id == charm_id)


@dataclass(frozen=True)
class Plan:
    """What is pencilled in: `ring[i]` is the charm id at place i, or None while empty. Free to change until
    committed. Start one with `start(case)`."""
    ring: tuple[str | None, ...]
