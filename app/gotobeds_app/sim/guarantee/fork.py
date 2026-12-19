"""The fork at an acceptance, the tools it may use, and the search for a path that finishes the commission."""

from dataclasses import dataclass, replace

from gotobeds_app.content import Library
from gotobeds_app.engine import (
    SLOT_HOURS, Command, EndSlot, Make, Next, Open, Refused, SetAside, Slot, Source, State, StayUp, Terms, Trade, WaitFor, World,
    apply, counted, counter, makeable, offers, recipe_for, slot_beats, terms_offered, waitable,
)

from ..deadlines import work_needs
from ..players.workings import threads
from .prune import hopeless


def fork_at(after: State, visit: str) -> State:
    """`after` with every promise but `visit`'s off the ledger: the player's own, which the fork drops."""
    return replace(after, ledger=tuple(o for o in after.ledger if o.visit == visit or not o.promised))


def needed(world: World, entry: Open) -> frozenset[str]:
    """What the work could use: the owed remedy and its recipe's inputs, the stock its night work uses up (`work_needs`:
    a calling back's bottle stock, a forgetting's herb-bed plants), every recipe for a forgetting's memories, and what a
    sourcing or trade bringing one of those wants in payment, closed over."""
    want: set[str] = set()
    if entry.owes is not None:
        want.add(entry.owes)
    want |= set(work_needs(world, entry))
    if entry.forgets is not None:
        want |= {x for r in world.content.recipes for x, _ in (*r.inputs, (r.makes, 1))}
    pays = [(set(x for x, _ in s.brings), s.wants) for s in world.content.sourcing]
    pays += [(set(v.offers), v.wants) for v in world.content.visits if v.kind == "trade"]
    grown = True
    while grown:
        size = len(want)
        want |= {x for m in list(want) if (r := recipe_for(world, m)) is not None for x, _ in r.inputs}
        want |= {w for brings, wants in pays if brings & want for w in wants}
        grown = len(want) > size
    return frozenset(want)


def _own_work(state: State, library: Library, world: World, entry: Open) -> list[Command]:
    out: list[Command] = []
    if entry.asking:
        out += [Terms(entry.visit, t.id) for t in terms_offered(state, world, entry)]
    if entry.owes is not None and state.held(entry.owes) > 0:
        out.append(SetAside(entry.visit))
    out += [Make(r.id, entry.visit) for r in makeable(state, world) if r.makes == entry.owes]
    if entry.at_night and state.slot is Slot.NIGHT:
        out += [w for w in threads(state, library, world, holding_only=True) if getattr(w, "visit", None) == entry.visit]
    return out


def _makes(state: State, world: World, entry: Open, need: frozenset[str]) -> list[Command]:
    """Makes toward the work: a recipe a forgetting would spend as a memory, or a remedy it needs (one a sourcing or
    trade wants in payment) the shop holds none of."""
    return [Make(r.id) for r in makeable(state, world) if r.makes != entry.owes and (
        (entry.forgets is not None and (r.id not in state.last_made or r.id in state.forgotten))
        or (r.makes in need and state.held(r.makes) == 0))]


def _brings(world: World, beat: str, need: frozenset[str]) -> bool:
    """`beat` is a trade offering, or a forager whose sourcing brings, something the work needs."""
    visit, scene = world.content.visit_by_id.get(beat), world.content.scene_by_id.get(beat)
    who = (visit.villager,) if visit is not None else scene.cast if scene is not None and scene.stops_by else ()
    return (visit is not None and visit.kind == "trade" and any(x in need for x in visit.offers)) or any(
        s.supply.kind == "forage" and s.supply.ref in who and any(x in need for x, _ in s.brings)
        for s in world.content.sourcing)


def _worth_waiting_for(state: State, world: World, need: frozenset[str]) -> bool:
    """A beat later in this slot brings something the work needs, so letting the one at the counter go alone, keeping
    the slot, can matter."""
    beats = slot_beats(state, world, state.day, state.slot)
    return any(_brings(world, b, need) for b in (*state.next_up, *beats[state.beat + 1:]))


def tools(state: State, library: Library, world: World, entry: Open, need: frozenset[str]) -> list[Command]:
    """The commands the fork tries from `state`, most likely to finish first, so the search's first path is usually the
    one that does: its own work, what brings something it needs that the shop holds none of, makes toward it, the slot ended, the counter's beat let go
    alone when a later one brings something, a stay-up when the night's hours fall short, and the waits."""
    out = _own_work(state, library, world, entry)
    binds = dict(counted(work_needs(world, entry)))
    out += [Source(o.sourcing.id) for o in offers(state, world)
            if o.refused is None and any(x in need and state.held(x) < binds.get(x, 1) for x, _ in o.sourcing.brings)]
    beat = counter(state, world)
    if beat is not None and _brings(world, beat, need) and beat in world.content.visit_by_id and world.content.visit_by_id[beat].kind == "trade":
        out.append(Trade(beat))
    out += _makes(state, world, entry, need)
    out.append(EndSlot())
    out += [Next()] if beat is not None and _worth_waiting_for(state, world, need) else []
    out += [StayUp()] if entry.at_night and state.slot is Slot.NIGHT and state.hours_left < SLOT_HOURS[Slot.NIGHT] else []
    out += [WaitFor(w.id) for w in waitable(state, world) if w.preview is not None and w.preview.arrives.day <= entry.due]
    return out


def finished(state: State, visit: str, due: int) -> bool | None:
    """True once the commission is set aside or concluded with a result, False once it lapsed or its day passed, None
    while it is still open."""
    entry = next((o for o in state.ledger if o.visit == visit), None)
    if entry is not None:
        return True if entry.set_aside else None if state.day <= due else False
    return any(b == visit and r != "none" for b, r in state.results)


@dataclass(frozen=True)
class Searched:
    found: bool | None
    """True: a path finishes it. False: none does. None: the budget ran out first."""
    states: int
    """States the search reached."""
    froze: bool
    """Some path reached the ending being fixed before the commission was done."""
    seen: tuple[State, ...]
    """Every state the search expanded, for the cause of a failure."""


def search(fork: State, library: Library, world: World, entry: Open, budget: int) -> Searched:
    """Depth first over `tools`, each state expanded once (its `turn` aside)."""
    need, stack, seen, froze = needed(world, entry), [fork], {replace(fork, turn=0)}, False
    expanded: list[State] = []
    while stack:
        state = stack.pop()
        expanded.append(state)
        if hopeless(state, world, entry):
            continue
        for command in reversed(tools(state, library, world, entry, need)):
            if len(seen) >= budget:
                return Searched(None, len(seen), froze, tuple(expanded))
            try:
                after = apply(state, command, world)
            except Refused:
                continue
            done = finished(after, entry.visit, entry.due)
            if done:
                return Searched(True, len(seen), froze, ())
            froze = froze or (done is None and after.ending is not None)
            key = replace(after, turn=0)
            if done is False or after.ending is not None or key in seen:
                continue
            seen.add(key)
            stack.append(after)
    return Searched(False, len(seen), froze, tuple(expanded))
