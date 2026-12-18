"""The whole content set as one frozen value: every kind `content_from_data` reads (`parse.py`), each entry a Type Object
from `model.py` or its kind's own module."""

from collections.abc import Mapping
from dataclasses import dataclass
from functools import cached_property
from types import MappingProxyType

from .assessor import Assessor
from .kinds.customers import Customers
from .kinds.days_passed import DaysPassed
from .kinds.dressing import Dressing
from .kinds.figure import Figure
from .kinds.idle import Idle
from .kinds.introductions import Introduction
from .kinds.shelves import Shelf
from .kinds.achievements import Achievement
from .kinds.lots import Lots
from .model_saltcote import Saltcote
from .model_endings import Endings
from .book import EMPTY_BOOK, Book
from .model_grimoire import EMPTY_GRIMOIRE, Grimoire
from .model_stock import CounterRemedy, Ingredient, Recipe, Ring, Sourcing
from .model import Line, Villager, Visit
from .model_when import When
from .model_days import Days, PlayedDay, Riding, Rumour, Scene


@dataclass(frozen=True)
class Content:
    villagers: tuple[Villager, ...]
    ingredients: tuple[Ingredient, ...]
    remedies: tuple[CounterRemedy, ...]
    lines: tuple[Line, ...]
    visits: tuple[Visit, ...]
    scenes: tuple[Scene, ...]
    days: Days
    recipes: tuple[Recipe, ...] = ()
    rings: tuple[Ring, ...] = ()
    rumours: tuple[Rumour, ...] = ()
    book: Book = EMPTY_BOOK
    sourcing: tuple[Sourcing, ...] = ()
    grimoire: Grimoire = EMPTY_GRIMOIRE
    assessor: Assessor | None = None
    """Who reads the church door each week and what each stage does; None: nobody comes."""
    saltcote: Saltcote | None = None
    """The Saltcote children Cobb counts; None: nobody counts them."""
    figure: Figure | None = None
    """What is said of Ebba's figure on the causeway when the window can't show her; None: nothing is."""
    idle: Idle | None = None
    """What a wait in the front room says; None: it says nothing."""
    shelves: tuple[Shelf, ...] = ()
    """The front room's arranging shelves; empty: there are none."""
    endings: Endings | None = None
    """Which ending each patron, pair or kind has, and the day one is decided; None: no ending is reached."""
    achievements: tuple[Achievement, ...] = ()
    exits: Mapping[str, tuple[str, ...]] | None = None
    """The shared exit lines for each way a visit can end but a trade, one said where a visit has none of its own (the
    visit's place in `visits` picks which, so neighbours differ); None: a content set without them
    (docs/decisions/counter.md, "Every visit ends with the visitor going")."""
    introductions: tuple[Introduction, ...] = ()
    """How the shop's controls and mechanics are introduced, in priority order; empty: nothing is (`kinds/introductions.py`)."""
    customers: Customers | None = None
    """The pool the front room's ordinary customers are drawn from; None: nobody comes but the story's beats."""
    days_passed: DaysPassed | None = None
    """The fragments the shop's line for days passed unplayed is made of (`kinds/days_passed.py`); None: no line."""
    years_marks: Mapping[str, str] | None = None
    """The line the tie-off says for each band of the years spent that a payment crosses (`kinds/years_marks.py`); None: none."""
    dressing: Dressing | None = None
    """What stands in each of the room's places as the story goes (`kinds/dressing.py`); None: the room is never dressed."""
    lots: Lots | None = None
    """Which of a calendar event's sourcings come on each of its days (`kinds/lots.py`); None: all of them, every time."""
    reads: Mapping[str, When] = MappingProxyType({})
    """What each base scene reads, set by the loader: its own `when` with, for each beat a
    variant keys, a condition on the states of that beat no variant names. A scene not here reads its own `when`
    (`read_when`)."""

    @cached_property
    def visit_by_id(self) -> dict[str, Visit]:
        """The visits by id; the content never changes, and a sim looks beats up thousands of times a run."""
        return {v.id: v for v in self.visits}

    @cached_property
    def played_by_day(self) -> dict[int, PlayedDay]:
        """The played days by day number, the first in data order."""
        out: dict[int, PlayedDay] = {}
        for d in self.days.played:
            out.setdefault(d.day, d)
        return out

    @cached_property
    def second_chance(self) -> dict[str, str]:
        """The visit offering each visit again (`Visit.second_chance_of`), the first in data order."""
        out: dict[str, str] = {}
        for v in self.visits:
            if v.second_chance_of is not None:
                out.setdefault(v.second_chance_of, v.id)
        return out

    @cached_property
    def years_lines(self) -> frozenset[str]:
        """The lines a `when` on `years` gates: a villager's or a visit's news candidates and the idle closings."""
        news = (n for v in (*self.villagers, *self.visits) for n in v.news)
        closings = self.idle.closings if self.idle is not None else ()
        return frozenset(x.line for x in (*news, *closings) if x.when is not None and x.when.on_years)

    @cached_property
    def aftermath_by_beat(self) -> dict[str, str]:
        """Each beat's `aftermath` line, for the scenes and visits that name one (`counter/idle.py`)."""
        beats = (*self.scenes, *self.visits)
        return {b.id: b.aftermath for b in beats if b.aftermath is not None}

    @cached_property
    def heavy_beats(self) -> frozenset[str]:
        """The scenes and visits marked `heavy` (`counter/idle.py`)."""
        return frozenset(b.id for b in (*self.scenes, *self.visits) if b.heavy)

    @cached_property
    def earlier(self) -> dict[str, tuple[str, ...]]:
        """For each member of a scene's variant group, the members before it: its base's variants in order, the base
        last (`Scene.variants`); the first group in data order."""
        out: dict[str, tuple[str, ...]] = {}
        for s in self.scenes:
            for k, member in enumerate((*s.variants, s.id) if s.variants else ()):
                out.setdefault(member, (*s.variants, s.id)[:k])
        return out

    @cached_property
    def scene_by_id(self) -> dict[str, Scene]:
        return {s.id: s for s in self.scenes}

    @cached_property
    def line_by_id(self) -> dict[str, Line]:
        return {x.id: x for x in self.lines}

    @cached_property
    def returning(self) -> dict[str, str]:
        """Each return scene's visit: the visit whose `returns` names it (`counter/aside.py`)."""
        return {v.returns: v.id for v in self.visits if v.returns is not None}

    @cached_property
    def riding_by_day(self) -> dict[int, tuple[tuple[Riding, str | None, tuple[str, ...]], ...]]:
        """Each riding scene with the beats a played day places of its villager, worked out once per day (`counter/riding.py`)."""
        return {}


def read_when(content: Content, entry: Scene | Visit) -> When | None:
    """What `entry` reads: its own `when`, or for a base scene with variants that `when` with the states of each beat its
    variants key that none of them names (`Content.reads`). A check asking which states of a beat an entry reads asks
    this, never `entry.when`; a check of the data as written reads `entry.when`."""
    return content.reads.get(entry.id, entry.when)
