"""Whether a `when` can still come to hold (docs/decisions/trust.md, "A way's page shows when it can no longer be
finished"), read from where the calendar places the beats still to come, the ledger, the recorded results and each
patron's trust.

It is an upper bound, so a "no" is always true: a beat already settled stands where it stands; a beat still to come can
reach any state its kind can record (a visit owing a keeping or a releasing records the case's outcome, which the
engine cannot list, so any state, and night work records it only from that day's night); trust can rise by at most each still-possible visit's best `meets` for that patron
(`standing/patrons.py`, `TRUST_FOR`; a reply's `credits` moves another patron's; a remedy owed at the counter
moves it only once it can be handed over, `handed.py`) and fall by one per promise that can still break, never below the bond once
reached; asking cannot be unsaid, nor a way's piece unwritten, nor an entry meeting a fate unwritten, and one not
written yet can come to be while its `learned` can still hold; a ring, the marsh's hold, the heavier of two costs and a promise lapsed may stand in any band. Visits only one of which can move trust (waiting on one
beat in disjoint states, or one waiting on the other going unserved) count once, at the best of them.

A lapsed calling that stays (`back_room/call.py`) is still owed until its last day.

Once an ending is fixed nothing moves (`endings/after.py`): trust, asking, the ending and its door stand as recorded, a
commission on the ledger never settles, nothing stays callable, and of the beats still to come only those the freeze
lets come (the ending's own scenes) count. The marsh's hold still reads as the days pass, so it stays open.

`gone` names visits supposed to settle unserved, and `late` a visit supposed served no earlier than a place: what
`standing/ways.py` asks to find the last chance and its last day."""

from collections.abc import Iterable
from dataclasses import dataclass

from ..back_room.call import stayed
from ..content import Visit, When
from ..counter.order import slot_beats
from ..counter.waiting import waits_on
from .latest import latest
from ..day import ORDER, Slot
from ..standing.pages import way_state
from ..standing.patrons import BOND, never_asked, trust, worth
from ..state import State
from ..world import World
from ..endings.after import beats_on, frozen
from ..endings.fixed import fate_entries, fate_holds, fate_written
from .beat_state import holds, standing, when_of
from .handed import gain_by
from .kept import Kept
from .stood import missed, second_of, stands

Pos = tuple[int, int, int]
"""(day, slot index in `ORDER`, index among the slot's beats, `slot_beats`): what the player does now comes before the
beat at `here`'s index and every one after it, so a visit earlier in a slot can move what a later one waits on."""
END: Pos = (1 << 30, 0, 0)
"""After every placed beat: a `when` with no deadline."""
ANY = frozenset({"*"})
"""Any state at all: what a visit that owes a keeping or a releasing can record."""
_UNSETTLED = ("open", "owed", "unmet")


_placed = Kept[None, dict[str, tuple[int, int]]]()


def placed_at(world: World, beat: str) -> tuple[int, int] | None:
    """The day and slot index content places `beat` in, or None when it is placed nowhere. Indexed once per content: the
    readers above ask it for every beat still to come, many times a state."""
    kept = _placed.of(world.content)
    index = kept.get(None)
    if index is None:
        index = dict[str, tuple[int, int]]()
        for d in world.content.days.played:
            for i, slot in enumerate(ORDER):
                for b in d.beats[slot]:
                    index.setdefault(b, (d.day, i))
        kept[None] = index
    return index.get(beat)


def here(state: State) -> Pos:
    """The player's place: anything done now comes ahead of the slot's beats from `state.beat` on."""
    return state.day, ORDER.index(state.slot), state.beat


_come_kept = Kept[str, Pos | None]()


def to_come(state: State, world: World, beat: str) -> Pos | None:
    """Where `beat` still comes to the counter, or None when its slot is behind the player (a morning slept through
    brings its beats in the afternoon). Kept per state (`kept.py`)."""
    kept = _come_kept.of(state, world)
    if beat not in kept:
        kept[beat] = _to_come(state, world, beat)
    return kept[beat]


def _to_come(state: State, world: World, beat: str) -> Pos | None:
    at = placed_at(world, beat)
    if at is None:
        return None
    day, i = at
    day, i = later[0] if (day, i) < here(state)[:2] and (later := waits_on(state, world, beat)) else (day, i)  # waits
    if ORDER[i] is Slot.MORNING and state.asleep(day, Slot.MORNING):
        i = ORDER.index(Slot.AFTERNOON)
    if (day, i) < here(state)[:2] or frozen(state) and beat not in beats_on(state, world, day, ORDER[i], (beat,)):
        return None
    if beat in state.next_up and (day, i) == here(state)[:2]:
        return here(state)
    beats = slot_beats(state, world, day, ORDER[i])
    k = beats.index(beat) if beat in beats else -1
    return (day, i, k) if k >= 0 and (day, i, k) >= here(state) else None


def _visit(world: World, beat: str) -> Visit | None:
    return world.content.visit_by_id.get(beat)


def _records(world: World, beat: str) -> frozenset[str]:
    """Every state `beat` can come to stand in once it has come."""
    visit = _visit(world, beat)
    if visit is None:
        return frozenset({"seen", *(("handed",) if (s := world.content.scene_by_id.get(beat)) and s.collects else ())})
    if visit.kind == "trade":
        return frozenset({"traded", "left"})
    if any(r.at_night for r in visit.on_outcome.values()):
        return ANY
    return frozenset({"open", "owed", "none", "left", *visit.on_outcome})


@dataclass(frozen=True)
class Given:
    """What the caller supposes of visits still to settle: those in `gone` settle unserved; `late`'s visit, when set,
    settles no earlier than its place, as if the player served it only from then."""
    gone: frozenset[str] = frozenset()
    late: tuple[str, Pos] | None = None

    def first(self, beat: str, ready: Pos) -> Pos:
        """The earliest place `beat`, which could settle from `ready` on, settles."""
        return max(ready, self.late[1]) if self.late is not None and self.late[0] == beat else ready


def possible(state: State, world: World, when: When | None, before: Pos = END,
             gone: frozenset[str] = frozenset(), late: tuple[str, Pos] | None = None) -> bool:
    """`when` can still hold at some point before `before`: an upper bound, so False is certain. Kept per state
    (`kept.py`): a way's last chance asks again what its open or closed reading asked."""
    if when is None:
        return True
    kept, key = _possible_kept.of(state, world), (when, before, gone, late)
    if key not in kept:
        given = Given(gone, late)
        kept[key] = all(_cond(state, world, c, before, given, ()) for c in when.conditions)
    return kept[key]


_possible_kept = Kept[tuple[When, Pos, frozenset[str], tuple[str, Pos] | None], bool]()


def _cond(state: State, world: World, c: When, before: Pos, given: Given, path: tuple[str, ...]) -> bool:
    if frozen(state) and c.hold is None and c.beat is None:
        return holds(state, world, c)
    if c.hold is not None or c.on_ending:
        return True
    if c.asked is not None:
        return "asked" in c.states or never_asked(state, c.asked)
    if c.ring is not None or c.heavier is not None or c.returned is not None or c.slept is not None or c.made is not None or c.clue is not None or c.lapsed is not None or c.rival_trade is not None:
        return True
    if c.way is not None:
        return any(s != "unstarted" for s in c.states) or way_state(state, world, c.way) == "unstarted"
    if c.fate is not None:
        return _fate(state, world, c, before, given, path)
    if c.trust is not None:
        low, high = _trust_range(state, world, c.trust, before, given, path)
        return any(_overlaps(band, low, high) for band in c.states)
    return _beat(state, world, c.beat or "", frozenset(c.states), before, given, path)


def _fate(state: State, world: World, c: When, before: Pos, given: Given, path: tuple[str, ...]) -> bool:
    """An entry written stays written; one not yet written can still be while its `learned` can still hold."""
    if fate_holds(state, world, c.fate or "", c.states):
        return True
    written = fate_written(state, world, c.fate or "")
    return any(e.id in c.states and e.id not in written and isinstance(e.learned, When)
               and all(_cond(state, world, x, before, given, path) for x in e.learned.conditions)
               for e in fate_entries(world, c.fate or ""))


def _beat(state: State, world: World, beat: str, states: frozenset[str], before: Pos, given: Given,
          path: tuple[str, ...]) -> bool:
    """`beat` can come to stand in `states`: itself, or, while it stands unmet or missed, the visit offering it again."""
    if _settles(state, world, beat, states, before, given, path):
        return True
    again, first = second_of(world, beat), _visit(world, beat)
    return (again is not None and first is not None and again not in path
            and (standing(state, beat) == "unmet" or standing(state, beat) in missed(first))
            and _settles(state, world, again, states, before, given, path))


def _settles(state: State, world: World, beat: str, states: frozenset[str], before: Pos, given: Given,
             path: tuple[str, ...]) -> bool:
    now = stands(state, world, beat)
    if now == "none" and not frozen(state) and any(o.visit in (beat, second_of(world, beat)) for o in stayed(state, world)):
        now = "owed"
    if now not in _UNSETTLED or now in states:
        return now in states
    if beat in given.gone:
        return bool(states & {"none", "left"})
    if beat in path:
        return True
    reached = _records(world, beat)
    if now != "unmet":
        return (not frozen(state) and _settling(state, beat, given) <= before
                and (reached is ANY or bool(states & reached)))
    at = to_come(state, world, beat)
    if at is None or at >= before or not _comes(state, world, beat, at, given, (*path, beat)):
        at = latest(state, world, beat)  # a visit that waits may still come on its last day
        if at is None or at >= before or not _comes(state, world, beat, at, given, (*path, beat)):
            return False
    if not states & {"open", "owed"} and given.first(beat, _after(at)) > before:
        return False
    return reached is ANY or bool(states & reached)


def _settling(state: State, beat: str, given: Given) -> Pos:
    """The earliest place `beat`, already open or owed, can settle: night work owed is done at night, so no earlier than
    the night of the day it would settle on."""
    at = given.first(beat, here(state))
    return max(at, (at[0], ORDER.index(Slot.NIGHT), 0)) if any(o.visit == beat and o.at_night for o in state.ledger) else at


def _after(at: Pos) -> Pos:
    """The player's place once the beat at `at` has come."""
    return at[0], at[1], at[2] + 1


def _comes(state: State, world: World, beat: str, at: Pos, given: Given, path: tuple[str, ...]) -> bool:
    when = when_of(world, beat)
    return when is None or all(_cond(state, world, c, at, given, path) for c in when.conditions)


def _overlaps(band: str, low: int, high: int) -> bool:
    return {"wary": low < 0, "even": low < BOND and high >= 0, "close": high >= BOND}.get(band, False)


def _gain(visit: Visit, patron: str) -> int:
    """The most `visit` concluding can add to `patron`'s trust: a reply moves its `credits`, else the visit's villager."""
    return max((worth(r) for r in visit.on_outcome.values() if (r.credits or visit.villager) == patron), default=0)


def _can_break(visit: Visit) -> bool:
    return any(r.owes_work for r in visit.on_outcome.values())


_moving = Kept[str, tuple[Visit, ...]]()


def _movers(world: World, patron: str) -> tuple[Visit, ...]:
    """The visits that can move `patron`'s trust, theirs or another's crediting them, in data order; kept per content."""
    kept = _moving.of(world.content)
    if patron not in kept:
        kept[patron] = tuple(v for v in world.content.visits if v.villager == patron or _gain(v, patron) != 0)
    return kept[patron]


def _trust_range(state: State, world: World, patron: str, before: Pos, given: Given,
                 path: tuple[str, ...]) -> tuple[int, int]:
    """The lowest and highest trust `patron` can stand at before `before`."""
    live: list[tuple[Visit, int]] = []
    for v in _movers(world, patron):
        if v.id in given.gone or v.id in path:
            continue
        at = standing(state, v.id)
        if at in ("open", "owed") and (settle := _settling(state, v.id, given)) <= before:
            live.append((v, gain_by(state, world, v, patron, settle, False, before)))
        elif at == "unmet" and (pos := to_come(state, world, v.id)) is not None \
                and (settle := given.first(v.id, _after(pos))) <= before \
                and _comes(state, world, v.id, pos, given, (*path, v.id)):
            live.append((v, gain_by(state, world, v, patron, settle, settle == _after(pos), before)))
    gains = _alternatives(live)
    t = trust(state, patron)
    falls = sum(1 for v, _ in live if v.villager == patron and _can_break(v))
    return (t if t >= BOND else t - falls), t + sum(gains)


def _anchor(visit: Visit) -> tuple[str, frozenset[str]] | None:
    """The beat and states `visit` waits on, when its `when` is that one condition."""
    cs = visit.when.conditions if visit.when is not None else ()
    return (cs[0].beat, frozenset(cs[0].states)) if len(cs) == 1 and cs[0].beat is not None else None


def _exclusive(a: Visit, b: Visit) -> bool:
    """`a` and `b` cannot both move trust: they wait on one beat in states the other does not name (a visit waits only
    on settled states, so one of them never comes), or one waits on the other going unserved, when it moves nothing."""
    x, y = _anchor(a), _anchor(b)
    if x is not None and y is not None and x[0] == y[0] and not x[1] & y[1]:
        return True
    return any(w is not None and w[0] == other.id and w[1] <= {"none", "left"} for w, other in ((x, b), (y, a)))


def _alternatives(live: Iterable[tuple[Visit, int]]) -> list[int]:
    """The best gain of each group of visits only one of which can move trust (`_exclusive` pairwise); any other visit
    counts on its own."""
    groups: list[list[tuple[Visit, int]]] = []
    for v, gain in live:
        home = next((g for g in groups if all(_exclusive(v, u) for u, _ in g)), None)
        if home is None:
            groups.append([(v, gain)])
        else:
            home.append((v, gain))
    return [max(gain for _, gain in g) for g in groups]
