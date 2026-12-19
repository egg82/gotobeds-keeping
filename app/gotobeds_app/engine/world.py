"""What a save is played against: the calendar, the content, its diagnosis cases and its ring threading cases, as one
immutable value passed to `new_game`, `apply`, `replay` and `preview_wait`. The engine holds none of it itself.

The engine imports no minigame: a case reaches it as a `Diagnosis`, a `Keeping`, a `Release` or a `Calling`, which the app's content package
builds from the minigame's case and rules."""

from collections.abc import Mapping
from dataclasses import dataclass, field
from types import MappingProxyType
from typing import Protocol

from .calendar import Calendar
from .content import Content, Days

NO_CONTENT = Content((), (), (), (), (), (), Days((), ()), ())
"""Content with nothing in it: no played days, so every slot holds no beats."""


@dataclass(frozen=True)
class Misread:
    """A row of a case's table that a condition shows the other way from the customer's truth: the row's `name`, the
    `ring` that is its evidence (None for a plain row), what was `truth` and what the condition `has`, each "yes" or "no"."""
    name: str
    ring: str | None
    truth: str
    has: str


class Diagnosis(Protocol):
    def serve(self, condition: str, remedy: str) -> str:
        """The `outcome` id of `remedy` when the player commits `condition` and `remedy` (cured or worsened alike). Raises
        `Refused` with the minigame's code for a bad step (`unknown_condition`, `unknown_remedy`), or `fizzled` when the
        grimoire does not list that remedy for that condition. Pure: the same arguments always give the same answer."""
        ...

    def outcomes(self) -> Mapping[str, str]:
        """Each remedy id of the case, in its order, with the `outcome` id serving it leads to, whichever condition it is
        committed for. It says what a pick would come to, not whether the pick is allowed."""
        ...

    def name(self, remedy: str) -> str | None:
        """`remedy`'s name in this case, as its table shows it; None for a remedy the case lacks."""
        ...

    def said(self, remedy: str) -> str | None:
        """`remedy` as a villager says it inside a sentence, the case's `said` for it; None when the case has none."""
        ...

    def has_dose(self, remedy: str) -> bool:
        """Whether `remedy` is measured out when given; False for one the case marks as having no dose."""
        ...

    def treats_one(self, outcome: str) -> bool:
        """Every remedy leading to `outcome` treats exactly one condition, so the outcome id alone says which condition
        the remedy was given for."""
        ...

    def misread(self, condition: str) -> tuple[Misread, ...]:
        """The rows `condition` shows the other way from the customer's truth, in the case's row order; empty for a
        condition the truth leaves standing and for one the case lacks."""
        ...

    @property
    def ailment(self) -> str | None:
        """For a serious case (one that worsens untreated), the id of the condition its truth leaves standing, which a
        `when` on `pool` names as `ailment`; None for an ordinary case."""
        ...


class Keeping(Protocol):
    def tie(self, charms: tuple[str, ...]) -> str:
        """The `outcome` id of the ring threaded with `charms[i]` at place i, tied off. Raises `Refused` with the
        minigame's code for a bad step (`unknown_charm`, `bad_place` for more charms than places, `charm_used`,
        `incomplete_plan` for fewer), or `slack` when the ring does not hold. Pure."""
        ...

    @property
    def costs_more(self) -> frozenset[str]:
        """The `outcome` ids `tie` gives for a ring tied with its side effect, each costing a year over the keeping's
        price (`standing/costs.py`, `years_more`); empty for a case with no side effect."""
        ...


@dataclass(frozen=True)
class Released:
    """A releasing done: the case's authored `outcome` id, `partial` when the keeping still holds someone, and `frees`,
    the subjects now freed for good (those settled before included); `taken`, the charms taken off, in order."""
    outcome: str
    partial: bool
    frees: tuple[str, ...] = ()
    taken: tuple[str, ...] = ()


@dataclass(frozen=True)
class LetOut:
    """What the night card calls the part of a keeping a partial releasing lets out: the `button` that opens it, the
    `title` of the screen or board it opens, and the words of a `promise` to do it ("letting out one of Maud's days")."""
    button: str
    title: str
    promise: str


class Release(Protocol):
    @property
    def card(self) -> LetOut | None:
        """Its card's own words when it frees only part of its keeping; None when it undoes the whole, which the ring's
        name says (the content check holds both)."""
        ...

    @property
    def ring(self) -> str:
        """The content ring the releasing is from: a releasing that leaves nothing held ends that keeping."""
        ...

    @property
    def outcome(self) -> str:
        """The `outcome` id every releasing of this case records."""
        ...

    def one_tap(self, off: tuple[str, ...] = (), settled: tuple[str, ...] = ()) -> bool:
        """From the ring as it hangs, the releasing has one winning charm set and no guided First, so it plays in one
        tap: `unthread` with no charms takes that set off. Pure."""
        ...

    def takes_off(self, off: tuple[str, ...] = (), settled: tuple[str, ...] = ()) -> tuple[str, ...]:
        """The charms `unthread` with no charms takes off a releasing that plays in one tap; empty when it does not. Pure."""
        ...

    def unthread(self, charms: tuple[str, ...], off: tuple[str, ...] = (), settled: tuple[str, ...] = ()) -> Released:
        """Take `charms` off the ring as it hangs now (the charms in `off` already gone from the cord, the subjects in
        `settled` already freed by an earlier releasing) in that order, and unthread it. Raises `Refused` with the minigame's code for a bad step (`unknown_charm`, `charm_gone`,
        `settled`, `out_of_hours`), or `unreleased` when the plan does not release. Pure."""
        ...


@dataclass(frozen=True)
class Called:
    """A calling back done: the case's authored `outcome` id, and `uses`, the stock ingredients its layers use up (the
    sundew), in layer order."""
    outcome: str
    uses: tuple[str, ...] = ()


class Calling(Protocol):
    @property
    def ring(self) -> str | None:
        """The content ring the calling back hangs: a `calling_back` ring, held by the water, with no due date. None for
        an everyday bottle, which hangs nothing; the content checks keep it off every reply that owes a calling back."""
        ...

    def seal(self, layers: tuple[str, ...]) -> Called:
        """Put `layers` in a bottle, bottom first, and seal it. Raises `Refused` with the minigame's code for a bad step
        (`unknown_item`, `item_used`, `bottle_full`), or `uncalled` when the bottle calls the wrong thing. Pure."""
        ...

    @property
    def reaches(self) -> tuple[str, ...]:
        """The kind of each subject the case's goal comes to (`minigames.bottle.SUBJECT_KINDS`)."""
        ...

    @property
    def guided(self) -> bool:
        """As `Daylit.guided`: a bottle made up at the counter is a daylight form too."""
        ...

    @property
    def binds(self) -> tuple[str, ...]:
        """As `Daylit.binds`: none for a bottle, whose stock depends on its layers."""
        ...


MISS = "uncalled"
"""The refusal code of a daylight form that performs nothing: free, unrecorded, and said by the asker at the counter (the
reply's `daylight.miss` line)."""


class Daylit(Protocol):
    """A case a daylight form performs at the counter (`counter/daylight.py`): what its rules entry in `FORMS` finds by
    case id."""

    def seal(self, plan: tuple[str, ...], /) -> Called:
        """Perform the form by `plan` and say what it caused. Raises `Refused` with the form's code for a bad step, or
        `MISS` for one that performs nothing, so trying costs nothing. Pure."""
        ...

    @property
    def guided(self) -> bool:
        """The case walks the player through the whole making, to the seal: its own steps say what is wrong, so it needs no
        miss line."""
        ...

    @property
    def reaches(self) -> tuple[str, ...]:
        """The kind of each subject the form's goal reaches: all of them "harm" (the content check)."""
        ...

    @property
    def binds(self) -> tuple[str, ...]:
        """The stock ingredients the form uses up whatever its plan, one per unit (a smoke's bound herb-bed plants); what a
        plan's own layers use is `Called.uses`."""
        ...


@dataclass(frozen=True)
class Forgotten:
    """A forgetting done: the case's authored `outcome` id and `memories`, the herbs burnt: the worker pays a memory of
    their own for each."""
    outcome: str
    memories: int


class Forgetting(Protocol):
    @property
    def fewest(self) -> int:
        """The fewest memories any plan that forgets the case burns: the least it can be done for."""
        ...

    @property
    def herbs(self) -> int:
        """How many herbs the bundle holds: the most memories a plan can burn."""
        ...

    @property
    def named(self) -> str | None:
        """What a promise to forget the case says after "forgetting" ("her brother"); None for a case no reply owes."""
        ...

    @property
    def binds(self) -> tuple[str, ...]:
        """The stock ingredient each herb-bed plant bound into the bundle spends, one per herb in herb order: spent by every
        burn, whatever it lights."""
        ...

    def burn(self, light: str, wet: str | None, cut: str | None) -> Forgotten:
        """Light the bundle at `light`, with `wet` wetted and `cut` cut (None: none). Raises `Refused` with the
        minigame's code for a bad step (`unknown_herb`, `unknown_tie`, `never_burns`), or `unforgotten` when the plan
        does not forget. Pure."""
        ...


@dataclass(frozen=True)
class World:
    calendar: Calendar
    content: Content = NO_CONTENT
    cases: Mapping[str, Diagnosis] = field(default_factory=dict[str, Diagnosis])
    """Diagnosis case id to case; every `Visit.case` in `content` is a key (the content checks guarantee it)."""
    keepings: Mapping[str, Keeping] = field(default_factory=dict[str, Keeping])
    """Ring threading case id to case; every `Ring.threading` in `content` is a key (the content checks guarantee it)."""
    releases: Mapping[str, Release] = field(default_factory=dict[str, Release])
    """Unthreading case id to case; every `Reply.releases` in `content` is a key (the content checks guarantee it)."""
    callings: Mapping[str, Calling] = field(default_factory=dict[str, Calling])
    """Calling case id to case; every `Reply.calls` in `content` is a key (the content checks guarantee it)."""
    forgettings: Mapping[str, Forgetting] = field(default_factory=dict[str, Forgetting])
    """Forgetting case id to case; every `Reply.forgets` in `content` is a key (the content checks guarantee it)."""
    knots: Mapping[str, Daylit] = field(default_factory=dict[str, Daylit])
    """Daylight knot case id to case: an everyday ring threading, tied at the counter (`counter/daylight.py`); every
    `knot` daylight form in `content` names a key (the content checks guarantee it)."""
    smokes: Mapping[str, Daylit] = field(default_factory=dict[str, Daylit])
    """Smoke case id to case: a bundle of herbs bound at the counter for the household to light (`counter/daylight.py`);
    every `smoke` daylight form in `content` names a key (the content checks guarantee it)."""

    def __post_init__(self) -> None:
        object.__setattr__(self, "cases", MappingProxyType(dict(self.cases)))
        object.__setattr__(self, "keepings", MappingProxyType(dict(self.keepings)))
        object.__setattr__(self, "releases", MappingProxyType(dict(self.releases)))
        object.__setattr__(self, "callings", MappingProxyType(dict(self.callings)))
        object.__setattr__(self, "forgettings", MappingProxyType(dict(self.forgettings)))
        object.__setattr__(self, "knots", MappingProxyType(dict(self.knots)))
        object.__setattr__(self, "smokes", MappingProxyType(dict(self.smokes)))
