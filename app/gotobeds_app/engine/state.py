"""A save's state: an immutable value, so a refused command cannot have changed anything."""

from dataclasses import dataclass, fields, is_dataclass
from enum import Enum
from functools import cache
from types import NoneType, UnionType
from typing import Any, TypeGuard, Union, get_args, get_origin, get_type_hints

from .day import Slot
from .endings.reached import Reached


@dataclass(frozen=True)
class Open:
    """A commission on the ledger: diagnosis visit `visit`, servable until the end of day `due`. Once diagnosed with an
    outcome that promises work, it is owed: `outcome` is the diagnosis's outcome id, and one of `owes` names the counter
    remedy to hand over, `works` the ring to thread at night (`back_room/night.py`), `releases` the unthreading case to
    release at night (`back_room/release.py`), `calls` the calling case to seal at night (`back_room/call.py`) or
    `forgets` the forgetting case to burn at night (`back_room/forgetting.py`); all None until then."""
    visit: str
    due: int
    owes: str | None = None
    outcome: str | None = None
    works: str | None = None
    releases: str | None = None
    calls: str | None = None
    forgets: str | None = None
    set_aside: bool = False
    """One of `owes` is set aside for it, out of stock (`counter/aside.py`): no one else can be given it, the commission
    no longer lapses, and its villager calls back for it at the next front-room slot entered."""
    asking: bool = False
    """Its terms are being asked (`counter/terms.py`): promised night work whose reply has terms, none taken yet; until
    the visit leaves the counter or the slot ends. What was taken is `State.terms`."""

    @property
    def at_night(self) -> bool:
        """The work owed is done at night: a ring to thread, a keeping to release, a calling back to seal or a bundle to
        burn."""
        return self.works is not None or self.releases is not None or self.calls is not None or self.forgets is not None

    @property
    def promised(self) -> bool:
        """Work was promised: a remedy to hand over, or night work."""
        return self.owes is not None or self.at_night


@dataclass(frozen=True)
class Hung:
    """A ring on the back-room wall: content ring `ring`, paid until day `due`, when it falls due for renewal and hangs
    slack until it gives way (`back_room/wall.py`); None for a calling back, which never falls due. `holders` are the villagers who can't let go of
    the kept thing; the keeping holds only while one is left. A partial releasing lets the ring out "like a hem"
    (`back_room/release.py`): `off` holds the charms taken off its cord so far, in the order taken, and `settled` the
    subjects freed for good, in the order freed; the next releasing opens the ring as they leave it."""
    ring: str
    due: int | None
    holders: tuple[str, ...] = ()
    off: tuple[str, ...] = ()
    settled: tuple[str, ...] = ()
    called: tuple[str, int] | None = None
    """(calling case, night) for a ring the shopkeeper called back (`back_room/call.py`); None for any other."""


@dataclass(frozen=True)
class Coming:
    """What a sourcing asked for brings, due at the dawn of day `day` (`supply/source.py`). `arrived`: it is in stock;
    kept through that day so the day's calendar still shows it, then dropped."""
    day: int
    sourcing: str
    arrived: bool = False


@dataclass(frozen=True)
class Warm:
    """What a heavy beat is still owed in warm lines (`counter/warm.py`, the only writer). `settled`: how many of
    `State.results` were settled, so the heavy beats after it are owed a line. `first` and `later`: the days the debt may be
    paid on, the day it was first seen at a closing and the first later day one came (0: not yet). `rest`: the last closing
    was a warm line, so the next is not."""
    settled: int = 0
    first: int = 0
    later: int = 0
    rest: bool = False


@dataclass(frozen=True)
class State:
    seed: int
    day: int
    """1 on the first day; grows by one each time the night ends."""
    slot: Slot
    hours_left: int
    """Hours still to spend in this slot: never below 0."""
    turn: int
    """Commands applied so far: a save's log length."""
    draws: tuple[tuple[str, int], ...] = ()
    """How many items each chance stream has drawn, as (stream, count) pairs sorted by stream; a stream never drawn
    is absent."""

    beat: int = 0
    """How many of the current slot's beats are behind the player; the next is the one at the counter (`counter/order.py`)."""
    next_up: tuple[str, ...] = ()
    """Beats that come ahead of the slot's beats not yet behind: the beat that was at the counter when a command made a
    beat passed over earlier in the slot come, then the ones it made come (`counter/order.py`). Empty on entering a slot."""
    ledger: tuple["Open", ...] = ()
    """Open commissions, in the order they opened."""
    results: tuple[tuple[str, str], ...] = ()
    """(beat id, result) for every beat concluded, in order: a remedy's `outcome` id, `"traded"`, `"left"`, `"seen"`,
    or `"none"` for a commission whose deadline passed unserved."""
    stock: tuple[tuple[str, int], ...] = ()
    """What the shop holds, as (ingredient or counter remedy id, count) pairs sorted by id; an id held 0 times is
    absent (`stock.py`)."""

    workings: tuple[tuple[int, str], ...] = ()
    """(day, kind) for every working done, by the night it was done on, in order: `"keeping"` (a threading or a renewal,
    paid in years: `standing/costs.py`), `"calling_back"` (years too, `back_room/call.py`), `"forgetting"` (a memory) or `"releasing"` (a morning's sleep,
    `back_room/release.py`). A stay-up is not a working and is not listed. The marsh's hold reads it (`marsh/hold.py`)."""
    trust: tuple[tuple[str, int], ...] = ()
    """Each patron's trust, as (villager id, trust) pairs sorted by id; a patron never moved is absent and reads 0
    (`standing/patrons.py`)."""
    made: tuple[tuple[str, int], ...] = ()
    """How many times each recipe has been made, as (recipe id, count) pairs sorted by id; never made is absent
    (`make.py`). A make that stops on a kept input does not count."""
    last_made: tuple[str, ...] = ()
    """The recipes made, oldest make first: a recipe sits at its latest make (`make.py`); forgetting takes it out."""
    wall: tuple[Hung, ...] = ()
    """The rings on the back-room wall, in the order they were hung (`back_room/wall.py`)."""
    asked: tuple[tuple[str, str], ...] = ()
    """(ring id, asker) for every keeping the shop promised, in the order promised: who asked for it outright, a
    villager id or `"shop"` (`standing/patrons.py`). Never removed: undoing a keeping does not unsay the asking."""
    coming: tuple[Coming, ...] = ()
    """What sourcings asked for bring on a later day, in the order asked (`supply/source.py`)."""
    released: tuple[tuple[str, str], ...] = ()
    """(ring id, how) for every keeping that ended, in order: `"lapsed"` (left slack past its last day), `"let_go"` (its
    last holder let go) or `"released"` (unthreaded whole, `back_room/release.py`); its ring is off the wall
    (`back_room/wall.py`)."""
    slept: tuple[int, ...] = ()
    """Each day whose morning the shopkeeper sleeps through, paid for a releasing the night before, in order: that
    morning is shut, as a slot the calendar closes is (`slots.py`), and its beats come in the afternoon instead."""
    forgotten: tuple[str, ...] = ()
    """The recipes whose memory the shopkeeper has spent, in order: each one a blank jar label until it is made again,
    at its first-make hours (`standing/costs.py`, `make.py`)."""

    name: str | None = None
    """The player's own name, set once by the save's first command (`standing/you.py`); None until then."""
    gender: str | None = None
    """`"she"`, `"he"` or `"they"`: how lines refer to the player; set with `name`."""
    earned_name: bool = False
    """The first remedy of the player's own recipe has been handed over: from here lines may call the player by `name`."""

    learned: tuple[tuple[str, int], ...] = ()
    """(grimoire entry id, day) for every entry written, in the order written: the first time its `learned` held
    (`standing/known.py`). Never removed. An entry with no `learned` is on the page from the start and is not listed."""
    used: tuple[tuple[str, int], ...] = ()
    """(ingredient id, day) for each ingredient the first time making something used it up, in that order."""
    terms: tuple[tuple[str, str], ...] = ()
    """(visit id, term id) for each night job's terms as the asking closed, in order: the term taken, or the reply's
    `"nothing"` term when none was (`counter/terms.py`). Never removed; paid only if the work concludes."""
    ending: Reached | None = None
    """The ending, fixed by the first command that reached it (`endings/pick.py`, `fix`); None until then."""
    forgot_ebba: bool = False
    """The shopkeeper has forgotten Ebba, written by an ending's scene (`endings/after.py`, `scene_step`): from then on
    the page names her as nobody they remember."""
    kept_label: str | None = None
    """The label the shopkeeper kept back when the blank labels were written in, by an ending's scene: `"blank"`, one
    they can't place, or `"her_name"`, in their own hand and saying Ebba; None before."""
    tried: tuple[tuple[str, int], ...] = ()
    """(recipe id, day) for each recipe the first time a `Make` of it was committed, whether it made anything or a kept
    input stopped it, in that order (`standing/known.py`)."""
    clues: tuple[tuple[str, int], ...] = ()
    """(shelf id, day) for each shelf's clue the first time the player saw it, in that order (`counter/clue.py`)."""
    diagnosed: tuple[tuple[str, str, str], ...] = ()
    """(visit id, condition id, remedy id) for each diagnosis served, in order: what the player named and gave, which
    the result's `outcome` id alone cannot say (a case's remedies may share one). Its case record reads it."""

    passed: tuple[str, ...] = ()
    """The beats that went, by the slot or the day ending, before they reached the counter, in order; a beat the player
    let go by `Next`, or acted on, is not listed. `standing/met.py` reads it."""
    wants: tuple[str, ...] = ()
    """The scenes whose want stands on the ledger, in the order seen (`counter/wants.py`)."""
    wants_passed: tuple[str, ...] = ()
    """The scenes whose want an `EndSlot` walked past while it held the slot, in order: it never holds a slot again
    (`counter/wants.py`, `walk_past`)."""
    met: tuple[str, ...] = ()
    """The villagers who have been at the counter, in order, each once: the one record of who is met
    (`standing/met.py`). Written wherever a beat of theirs reaches the counter and goes or is acted on (`counter/visits.py`,
    `meet`); a beat let go unreached leaves it alone."""
    returned: tuple[int, str] | None = None
    """(day, villager id) of the last return scene shown (`counter/visits.py`, `go`); None before. A `when` on `returned`
    reads it: whether a return was shown this day."""
    introducing: bool = False
    """The "Introduce the shop" switch (`counter/introduce.py`), set by the save's `Name` and by `IntroduceShop`."""
    bar_introduced: bool = False
    """Every step for a bar control counts as done: the save was named before introductions existed, so nothing in it
    greys mid-story, though its mechanics' steps still come (`standing/you.py`)."""
    introduced: tuple[tuple[str, int, Slot, bool], ...] = ()
    """(introduction id, day, slot, shown) for each step done or skipped, in order; `shown` when it was the step on
    screen, which uses up that slot's quiet moment. Kept while the switch is off, so turning it back on brings back only
    the steps not done."""

    said: tuple[tuple[str, str], ...] = ()
    """(where, line id) for each once-limited line that was shown, in order: `where` is what showed it (a visit id for a
    news candidate with a `when`), and the record is what a later once-limited line and a `when` on `said` read
    (`counter/said.py`). A line that may repeat is never written. Added at format 2."""

    warm: Warm = Warm()
    """The warm lines heavy beats are still owed (`counter/warm.py`). Added at format 3."""

    def drawn(self, stream: str) -> int:
        return dict(self.draws).get(stream, 0)

    def held(self, item: str) -> int:
        return dict(self.stock).get(item, 0)

    def asleep(self, day: int, slot: Slot) -> bool:
        """The shopkeeper sleeps through `slot` on `day`: a morning after a releasing."""
        return slot is Slot.MORNING and day in self.slept


type Wire = dict[str, object]


def state_to_wire(state: State) -> Wire:
    """The state as JSON-shaped data: a dataclass is an object of its fields, a tuple a list, an enum its value."""
    return _fields(state)


def state_from_wire(data: Wire) -> State:
    """The state `state_to_wire` gave; ValueError for data of any other shape."""
    found = _decode(State, data)
    if not isinstance(found, State):
        raise ValueError("not a state")
    return found


def _fields(value: Any) -> Wire:
    return {f.name: _encode(getattr(value, f.name)) for f in fields(value)}


def _encode(value: object) -> object:
    if is_dataclass(value) and not isinstance(value, type):
        return _fields(value)
    if isinstance(value, Enum):
        return value.value
    if _is_tuple(value):
        return [_encode(v) for v in value]
    if value is None or isinstance(value, (bool, int, str)):
        return value
    raise ValueError(f"no stored form for {type(value).__name__}")


@cache
def _hints(kind: type) -> dict[str, Any]:
    return get_type_hints(kind)


def _decode(hint: Any, data: object) -> object:
    origin, args = get_origin(hint), get_args(hint)
    if origin in (Union, UnionType):
        kinds = [a for a in args if a is not NoneType]
        if data is None and NoneType in args:
            return None
        if len(kinds) != 1:
            raise ValueError(f"no stored form for {hint}")
        return _decode(kinds[0], data)
    if origin is tuple:
        items = _list(data)
        if len(args) == 2 and args[1] is Ellipsis:
            return tuple(_decode(args[0], d) for d in items)
        if len(items) != len(args):
            raise ValueError(f"{len(items)} items for {hint}")
        return tuple(_decode(a, d) for a, d in zip(args, items))
    if isinstance(hint, type) and is_dataclass(hint):
        found, hints = _object(data), _hints(hint)
        if set(found) != {f.name for f in fields(hint)}:
            raise ValueError(f"fields {sorted(found)} for {hint.__name__}")
        return hint(**{name: _decode(hints[name], value) for name, value in found.items()})
    if isinstance(hint, type) and issubclass(hint, Enum):
        return hint(data)
    if hint in (bool, int, str) and isinstance(data, hint) and not (hint is int and isinstance(data, bool)):
        return data
    raise ValueError(f"{type(data).__name__} for {hint}")


def _is_tuple(value: object) -> TypeGuard[tuple[object, ...]]:
    return isinstance(value, tuple)


def _is_list(data: object) -> TypeGuard[list[object]]:
    return isinstance(data, list)


def _is_object(data: object) -> TypeGuard[dict[str, object]]:
    return isinstance(data, dict)


def _list(data: object) -> list[object]:
    if not _is_list(data):
        raise ValueError(f"{type(data).__name__} for a list")
    return data


def _object(data: object) -> dict[str, object]:
    if not _is_object(data):
        raise ValueError(f"{type(data).__name__} for an object")
    return data
