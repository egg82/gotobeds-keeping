"""The diagnosis case and the player's plan, as frozen values. Everything the rules act on is an id; the `name` and
`ends` strings are display words only and nothing matches on them (docs/decisions/principles.md, "Behaviour keys on
fields, never on words")."""
from collections.abc import Mapping
from dataclasses import dataclass, field
from types import MappingProxyType
from typing import Literal

Mark = Literal["yes", "no"]
Has = Literal["yes", "no", "either"]
MARKS: tuple[str, ...] = ("yes", "no")
HAS_VALUES: tuple[str, ...] = ("yes", "no", "either")


def freeze[K, V](m: Mapping[K, V]) -> Mapping[K, V]:
    """A read-only copy, so a frozen dataclass holding it cannot be changed through it."""
    return MappingProxyType(dict(m))


@dataclass(frozen=True)
class Feature:
    """One row of the reading: a yes/no fact about the customer's dreams. `ring` names the keeping that is its evidence,
    shown beside it; the content load checks it is a ring, and the rules never read it. `family` names a case family
    (the line its visits' requests open on) whose last grimoire record is the row's evidence: such a row is evidence
    only, never marked, so no condition's `has` and no truth names it (`markable`)."""
    id: str
    name: str
    ring: str | None = None
    family: str | None = None

    @property
    def markable(self) -> bool:
        """The player marks this row yes or no; an evidence-only row (one naming a family) is read, never marked."""
        return self.family is None


@dataclass(frozen=True)
class Condition:
    """What a customer may be suffering. `has[feature id]` is what the condition shows for that feature: `"yes"`,
    `"no"`, or `"either"` (agrees with any mark). `has` names every markable feature of the case. `ends` is the grimoire's line."""
    id: str
    name: str
    ends: str
    has: Mapping[str, Has]

    def __post_init__(self) -> None:
        object.__setattr__(self, "has", freeze(self.has))


@dataclass(frozen=True)
class Remedy:
    """Something the shopkeeper can give; front-counter remedies cost nothing. `outcome` is an opaque id naming the
    story consequence of serving it, authored with the remedy: diagnosis never interprets it except to require that
    winning remedies differ in it (solver check 4), and content keys flags on it."""
    id: str
    name: str
    outcome: str
    did: str | None = None
    """What the shopkeeper writes they did, past tense ("Asked her about the door."), for the case's record in the
    grimoire; display words only, never read by the rules."""
    said: str | None = None
    """The remedy as a noun in a sentence a villager says ("hot salt bag"): lower case, no article, no tail; display words
    only, read where a line says what was given."""
    no_dose: bool = False
    """Nothing is measured out when it is given (rest, heartsease and company), so a line about taking it as written
    cannot be said of it."""


@dataclass(frozen=True)
class Case:
    """One customer's table. `treats[condition id]` is the remedy ids the grimoire says treat that condition (every
    condition has an entry, possibly empty). `truth[feature id]` is the customer's real mark for every markable feature
    (`marked`); the
    true conditions are the ones the truth marks leave standing, never a stored answer (`check_case` requires exactly
    `standing_wanted`). `dilemma` marks a case whose truth leaves two conditions standing, both true, so no reading
    chooses between them. Build with `case_from_data`."""
    id: str
    features: tuple[Feature, ...]
    conditions: tuple[Condition, ...]
    remedies: tuple[Remedy, ...]
    treats: Mapping[str, tuple[str, ...]]
    truth: Mapping[str, Mark]
    dilemma: bool = False

    @property
    def marked(self) -> tuple[str, ...]:
        """The ids of the features the player marks, in case order: every feature but an evidence-only row."""
        return tuple(f.id for f in self.features if f.markable)

    @property
    def standing_wanted(self) -> int:
        """How many conditions the truth must leave standing: two for a dilemma, else one."""
        return 2 if self.dilemma else 1

    def __post_init__(self) -> None:
        object.__setattr__(self, "treats", freeze(self.treats))
        object.__setattr__(self, "truth", freeze(self.truth))

    def condition(self, condition_id: str) -> Condition:
        return next(c for c in self.conditions if c.id == condition_id)

    def remedy(self, remedy_id: str) -> Remedy:
        return next(r for r in self.remedies if r.id == remedy_id)


@dataclass(frozen=True)
class Plan:
    """What is pencilled in so far: marks (feature id to `"yes"`/`"no"`; an unmarked feature is absent) and the chosen
    condition and remedy, either of which may be unset. Free to change until committed."""
    marks: Mapping[str, Mark] = field(default_factory=dict[str, Mark])
    condition: str | None = None
    remedy: str | None = None

    def __post_init__(self) -> None:
        object.__setattr__(self, "marks", freeze(self.marks))


def mark_of(value: str) -> Mark:
    """`value` as a `Mark`; ValueError for anything but `"yes"` and `"no"`."""
    if value == "yes":
        return "yes"
    if value == "no":
        return "no"
    raise ValueError(value)


def has_of(value: str) -> Has:
    """`value` as a `Has`; ValueError for anything but `"yes"`, `"no"` and `"either"`."""
    return "either" if value == "either" else mark_of(value)
