"""The ring case, its guide and the player's plan, as frozen values. Everything the rules act on is an id or a `kind`;
`name`, `rule` and the guide's lines are display words and nothing matches on them (docs/decisions.md, "Behaviour keys
on fields, never on words")."""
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


def freeze[K, V](m: Mapping[K, V]) -> Mapping[K, V]:
    return MappingProxyType(dict(m))


@dataclass(frozen=True)
class Subject:
    """Someone or something a charm can name."""
    id: str
    name: str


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
    """A guided First: its steps in order, the last of them the only `Commit`, and the closing walk-through."""
    steps: tuple[Step, ...]
    walk: tuple[str, ...]


@dataclass(frozen=True)
class Case:
    """One keeping to thread. `places` round the cord, filled from `charms` one to a place (a case may offer more
    charms than places). `goal` is the subject the keeping is for. `holds[verdict]` is the authored `outcome` id of a
    ring whose goal reading is that verdict (only `fast` and `asked` can appear); a ring with any other verdict does
    not hold. `years` is what tying it off costs the worker, paid only by a ring that holds. Build with
    `case_from_data`."""
    id: str
    places: int
    charms: tuple[Charm, ...]
    subjects: tuple[Subject, ...]
    goal: str
    holds: Mapping[str, str]
    years: int
    guide: Guide | None

    def __post_init__(self) -> None:
        object.__setattr__(self, "holds", freeze(self.holds))

    def charm(self, charm_id: str) -> Charm:
        return next(c for c in self.charms if c.id == charm_id)


@dataclass(frozen=True)
class Plan:
    """What is pencilled in: `ring[i]` is the charm id at place i, or None while empty. Free to change until
    committed. Start one with `start(case)`."""
    ring: tuple[str | None, ...]
