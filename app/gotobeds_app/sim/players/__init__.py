"""Seeded players: each picks one command from what the state allows. `random` wanders (and may try what is refused,
declining now and then); `diligent` threads the rings it owes, releases the keepings it owes, calls back what it owes
(asking for the sundew a bottle needs), burns the bundles it owes and renews the slack rings on the wall, hands over what
it owes, makes what it owes and lacks or a want holding the slot names (sourcing an input it can't make it from), serves
every commission with a winning answer, takes one of an ask visit's picks at random (one owing a forgetting only when its memories pay the
cheapest burn), then lets the day go, reading the years price (`price.py`); `obliging` does the same but serves what each
villager asked for where a remedy meets the request, so it plays the back room's promised work and pays into the marsh."""

import random
from collections.abc import Callable, Iterator
from functools import cache

from gotobeds_app.content import Library
from gotobeds_app.content.unthreadings import hanging
from gotobeds_app.engine import (
    TRADE_HOURS, Burn, CallBack, Choose, Command, Decline, EndSlot, HandOver, Make, Next, ReleaseWork, Renew, Serve, Source, State,
    Thread, Terms, Trade, Unthread, Visit, terms_offered,
    Wait, WaitFor, Waitable, World, call_work, counter, forget_work, holds_through, makeable, memories_at_stake, night_work, offers,
    recipe_for, release_work, renewals, sourceable, waitable,
)
from gotobeds_app.engine.passing.empty import wanted_now
from gotobeds_app.minigames import bottle, forget, ring
from gotobeds_app.minigames.ring import unthread
from gotobeds_app.minigames.diagnosis import winners

from ..deadlines import calling_needs
from .price import heeding_price

Player = Callable[[State, Library, World, random.Random], Command]

_waits_of: list[tuple[State, World, tuple[Waitable, ...]]] = []


def waits(state: State, world: World) -> tuple[Waitable, ...]:
    """`waitable(state, world)`, kept for the state asked about last: one step asks the same state eight times over
    (the player's retries, then every command), and each listing previews every feast and event."""
    if not _waits_of or _waits_of[0][0] is not state or _waits_of[0][1] is not world:
        _waits_of[:] = [(state, world, waitable(state, world))]
    return _waits_of[0][2]


def _visit(world: World, beat: str | None) -> Visit | None:
    return next((v for v in world.content.visits if v.id == beat), None)


def serve_targets(state: State, library: Library, world: World) -> list[Visit]:
    """The diagnosis visits that can be served now: the one at the counter, then the open commissions not yet owed."""
    owed = {o.visit for o in state.ledger if o.promised}
    ids = [b for b in (counter(state, world), *(o.visit for o in state.ledger if not o.promised)) if b not in (None, *owed)]
    found = [v for i in dict.fromkeys(ids) if (v := _visit(world, i)) is not None and v.kind == "diagnosis"]
    return [v for v in found if v.case in library.cases]


def picks(state: State, world: World) -> list[Choose]:
    """A `Choose` per pick of the ask visit at the counter; empty when none is there."""
    visit = _visit(world, counter(state, world))
    if visit is None or visit.kind != "ask" or any(o.visit == visit.id for o in state.ledger):
        return []
    return [Choose(visit.id, p.outcome) for p in visit.picks]


def term_picks(state: State, world: World) -> list[Terms]:
    """A `Terms` per term offered now, for each commission asking terms."""
    return [Terms(o.visit, t.id) for o in state.ledger for t in terms_offered(state, world, o)]


def _answers(library: Library, visit: Visit) -> Iterator[Serve]:
    case = library.cases[visit.case or ""]
    return (Serve(visit.id, c.id, r.id) for c in case.conditions for r in case.remedies)


_TRIED: dict[tuple[int, bool], tuple[ring.Case, list[tuple[str, ...]]]] = {}


def _tried(library: Library, threading: str, holding_only: bool) -> list[tuple[str, ...]]:
    """A threading's charm lists, winners first. A case is unhashable and the player asks about it every step, so the
    answer is kept by the case's identity."""
    case = library.threadings[threading]
    kept = _TRIED.get((id(case), holding_only))
    if kept is None or kept[0] is not case:
        extra: tuple[ring.Ring, ...] = () if holding_only else ring.rings(case)
        kept = (case, [r.charms for r in dict.fromkeys((*ring.winners(case), *extra))])
        _TRIED[(id(case), holding_only)] = kept
    return list(kept[1])


def _plans(library: Library, work: ReleaseWork, winning_only: bool) -> list[tuple[str, ...]]:
    return list(_ordered_plans(hanging(library.unthreadings[work.release].case, work.off, work.settled), winning_only))


def _burns(case: forget.Case, winning_only: bool) -> tuple[forget.Plan, ...]:
    """A forgetting's winning plans first, then (unless `winning_only`) every other."""
    return tuple(dict.fromkeys((*forget.winners(case), *(() if winning_only else forget.plans(case)))))


@cache
def _ordered_plans(case: unthread.Case, winning_only: bool) -> tuple[tuple[str, ...], ...]:
    """The winning plans first, then (unless `winning_only`) every other: a releasing's plans are asked for at every
    step of a night it is owed, and a nine-charm ring has thousands."""
    every = unthread.plans(case)
    won = tuple(p for p in every if unthread.reading(case, unthread.Plan(p)).status == "released")
    return tuple(dict.fromkeys((*won, *(() if winning_only else every))))


type Working = Thread | Renew | Unthread | CallBack | Burn


_threads_of: list[tuple[State, World, bool, tuple[Working, ...]]] = []


def threads(state: State, library: Library, world: World, holding_only: bool) -> list[Working]:
    """A `Thread` per ring of each night's work listed, then an `Unthread` per plan of each releasing listed, then a
    `CallBack` per bottle of each calling back listed, then a `Burn` per plan of each forgetting listed, then a `Renew`
    of each slack ring listed: the ones that hold, release, call or forget first, or only those. Worked out
    once for the state and `holding_only` asked about last, as `waits` is."""
    if _threads_of and _threads_of[0][0] is state and _threads_of[0][1] is world and _threads_of[0][2] == holding_only:
        return list(_threads_of[0][3])
    out = _working(state, library, world, holding_only)
    _threads_of[:] = [(state, world, holding_only, tuple(out))]
    return out


def _working(state: State, library: Library, world: World, holding_only: bool) -> list[Working]:
    out: list[Working] = []
    for work in night_work(state, world):
        out += [Thread(work.visit, c) for c in _tried(library, work.threading, holding_only)]
    for release in release_work(state, world):
        out += [Unthread(release.visit, p) for p in _plans(library, release, holding_only)]
    for calling in call_work(state, world):
        case = library.callings[calling.calling].case
        tried = bottle.winners(case) if holding_only else (*bottle.winners(case), *bottle.bottles(case))
        out += [CallBack(calling.visit, b) for b in dict.fromkeys(tried)]
    for burning in forget_work(state, world):
        out += [Burn(burning.visit, p.light or "", p.wet, p.cut)
                for p in _burns(library.forgettings[burning.forgetting], holding_only)]
    for renewal in renewals(state, world):
        out.append(Renew(renewal.ring))
    return out


def every_command(state: State, library: Library, world: World) -> Iterator[Command]:
    """Every command worth trying from `state`, the ones most likely accepted first, ending in `EndSlot`."""
    beat = counter(state, world)
    if beat is not None:
        yield Next()
        yield Trade(beat)
    yield from picks(state, world)
    yield from term_picks(state, world)
    for visit in serve_targets(state, library, world):
        yield from _answers(library, visit)
    yield from (HandOver(o.visit) for o in state.ledger if o.owes is not None)
    yield from threads(state, library, world, holding_only=False)
    yield from (Make(r.id) for r in world.content.recipes)
    yield from (Source(s.id) for s in world.content.sourcing)
    yield Wait(1)
    yield from (WaitFor(w.id) for w in waits(state, world))
    yield EndSlot()


def random_player(state: State, library: Library, world: World, rng: random.Random) -> Command:
    beat = counter(state, world)
    targets = serve_targets(state, library, world)
    kinds: dict[str, int] = {"end_slot": 3, "wait": 1, "wait_for": 1, "make": 1, "source": 1}
    if beat is not None:
        kinds |= {"next": 4, "trade": 2, "decline": 1}
    if targets:
        kinds["serve"] = 5
    if picks(state, world):
        kinds["choose"] = 5
    if term_picks(state, world):
        kinds["terms"] = 5
    if state.ledger:
        kinds["hand_over"] = 3
    rings = threads(state, library, world, holding_only=False)
    if rings:
        kinds["thread"] = 3
    kind = rng.choices(list(kinds), list(kinds.values()))[0]
    match kind:
        case "next":
            return Next()
        case "trade":
            return Trade(beat or "")
        case "decline":
            return Decline(rng.choice([beat or "", *(o.visit for o in state.ledger)]))
        case "serve":
            return rng.choice(list(_answers(library, rng.choice(targets))))
        case "choose":
            return rng.choice(picks(state, world))
        case "terms":
            return rng.choice(term_picks(state, world))
        case "make":
            return Make(rng.choice(world.content.recipes).id) if world.content.recipes else EndSlot()
        case "hand_over":
            return HandOver(rng.choice(state.ledger).visit)
        case "source":
            here = [o.sourcing for o in offers(state, world)] or list(world.content.sourcing)
            return Source(rng.choice(here).id) if here else EndSlot()
        case "thread":
            return rng.choice(rings)
        case "wait":
            return Wait(rng.randint(1, 5))
        case "wait_for":
            return WaitFor(rng.choice(waits(state, world)).id)
        case _:
            return EndSlot()


def _owed_work(state: State, library: Library, world: World, avoid: frozenset[str]) -> Command | None:
    """A holding threading or renewal the night allows now, else a hand-over the shop can make now, else a make `make`
    would accept now of a remedy owed and not held or of a want holding the slot; none of them for a visit in `avoid`."""
    listed = (*night_work(state, world), *release_work(state, world), *call_work(state, world), *forget_work(state, world))
    ready = {w.visit for w in listed if w.refused is None} - avoid
    ready |= {r.ring for r in renewals(state, world) if r.refused is None}
    thread = next((t for t in threads(state, library, world, holding_only=True)
                   if (t.ring if isinstance(t, Renew) else t.visit) in ready), None)
    if thread is not None:
        return thread
    owing = [o for o in state.ledger if o.owes is not None and o.visit not in avoid]
    handable = next((o for o in owing if state.held(o.owes or "") > 0), None)
    if handable is not None:
        return HandOver(handable.visit)
    lacking = {o.owes for o in owing if state.held(o.owes or "") == 0}
    recipe = next((r for r in makeable(state, world) if r.makes in lacking or r.id in wanted_now(state, world)), None)
    needed = {x for o in state.ledger if o.calls is not None and o.visit not in avoid
              for x in calling_needs(world, o.calls) if state.held(x) == 0}
    return Make(recipe.id) if recipe is not None else source_for(state, world, lacking, needed)


def source_for(state: State, world: World, lacking: set[str | None], needed: set[str]) -> Source | None:
    """A sourcing `source` would accept now that brings an input of a recipe making a remedy in `lacking`, or an
    ingredient in `needed` (one an owed calling back's bottle uses up)."""
    wanted = needed | {x for m in lacking if m is not None and (r := recipe_for(world, m)) is not None for x, _ in r.inputs}
    found = next((s for s in sourceable(state, world) if any(x in wanted for x, _ in s.brings)), None)
    return Source(found.id) if found is not None else None


def _asked(library: Library, visit: Visit) -> Serve | None:
    """A serve of `visit` with a remedy whose reply meets the request, from a condition the grimoire says it treats."""
    case = library.cases[visit.case or ""]
    return next((Serve(visit.id, c, r) for c, remedies in case.treats.items() for r in remedies
                 if (reply := visit.on_outcome.get(case.remedy(r).outcome)) is not None and reply.meets == "request"), None)


def _serve(library: Library, visit: Visit, rng: random.Random, obliging: bool) -> Serve:
    asked = _asked(library, visit) if obliging else None
    if asked is not None:
        return asked
    answer = rng.choice(winners(library.cases[visit.case or ""]))
    return Serve(visit.id, answer.condition, answer.remedy)


def _payable(state: State, world: World, choose: Choose) -> bool:
    reply = (v.on_outcome.get(choose.pick) if (v := _visit(world, choose.visit)) else None)
    n = world.forgettings[reply.forgets].fewest if reply is not None and reply.forgets is not None else 0
    return len(memories_at_stake(state, n)) >= n


def ring_horizon(state: State) -> int:
    """The last day a wait may arrive on without leaving a hanging ring unrenewed: the earliest day a ring still on the
    wall gives way (a ring with no due date never does)."""
    lasts = (last for h in state.wall if (last := holds_through(h)) is not None and last >= state.day)
    return min(lasts, default=state.day + 10**6)


def working_player(state: State, library: Library, world: World, rng: random.Random, obliging: bool,
                   avoid: frozenset[str] = frozenset()) -> Command:
    """The `diligent` (or `obliging`) player's choice, leaving alone every visit in `avoid`: never served, handed over
    or threaded, and let go when it is at the counter."""
    work = _owed_work(state, library, world, avoid)
    if work is not None:
        return work
    targets = [v for v in serve_targets(state, library, world) if v.id not in avoid]
    if targets:
        return _serve(library, targets[0], rng, obliging)
    choices = term_picks(state, world) or [c for c in picks(state, world) if _payable(state, world, c)]
    if choices:
        return rng.choice(choices)
    beat = counter(state, world)
    if beat is not None:
        visit = _visit(world, beat)
        return Trade(beat) if visit is not None and visit.kind == "trade" and state.hours_left >= TRADE_HOURS else Next()
    night = (*night_work(state, world), *release_work(state, world), *call_work(state, world), *forget_work(state, world))
    if any(w.visit not in avoid for w in night) or renewals(state, world):
        return EndSlot()  # a wait would give up the nights the owed threading or renewal needs
    later = [w for w in waits(state, world) if w.preview is not None and w.preview.arrives.day <= ring_horizon(state)]
    if not (later and rng.random() < 0.25):
        return EndSlot()
    lacking = any(o.owes is not None and o.visit not in avoid and state.held(o.owes) == 0 for o in state.ledger)
    return EndSlot() if lacking else WaitFor(rng.choice(later).id)  # a wait would give up the afternoon that sources it


def diligent_player(state: State, library: Library, world: World, rng: random.Random) -> Command:
    return heeding_price(state, world, working_player(state, library, world, rng, obliging=False))


def obliging_player(state: State, library: Library, world: World, rng: random.Random) -> Command:
    return working_player(state, library, world, rng, obliging=True)


PLAYERS: dict[str, Player] = {"random": random_player, "diligent": diligent_player, "obliging": obliging_player}
