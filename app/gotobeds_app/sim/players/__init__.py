"""Seeded players: each picks one command from what the state allows. `random` wanders (and may try what is refused,
declining now and then, but never what a guided First's visit holds back: it serves it);
`diligent` threads the rings it owes, releases the keepings it owes, calls back what it owes (asking for the sundew a bottle
needs), burns the bundles it owes and renews the slack rings on the wall, sets a shelf remedy aside for what it owes, makes
what it owes and lacks for the promise it sets it aside for, or what a want holding the slot names (sourcing an input it can't make it from), serves every commission
with a winning answer, takes one of an ask visit's picks at random (one owing a forgetting only when its memories pay the
cheapest burn), then lets the day go, reading the years price (`price.py`); `obliging` does the same but serves what each
villager asked for where a remedy meets the request, so it plays the back room's promised work and pays into the marsh.
Each settles a scarce remedy its own way (`for_whom`): `diligent` sets it aside for the promise due soonest, `obliging`
for the one made first, `random` for any owed one or none."""

import random
from collections.abc import Callable, Iterator
from dataclasses import dataclass

from gotobeds_app.content import Library
from gotobeds_app.engine import (
    TRADE_HOURS, Choose, Command, Decline, EndSlot, Make, Next, Open, Renew, Serve, SetAside, Source, State,
    Terms, Trade, Visit, terms_offered,
    Wait, WaitFor, Waitable, World, call_work, counter, forget_work, guided_open, holds_through, makeable, memories_at_stake, night_work, offers,
    recipe_for, release_work, renewals, sourceable,
)
from gotobeds_app.engine.passing.empty import wanted_now
from gotobeds_app.minigames.diagnosis import winners

from ..deadlines import calling_needs
from .picks import picks
from .price import heeding_price
from .stocking import asking_first
from .waiting import arrival, wait_targets, waits
from .workings import threads

Player = Callable[[State, Library, World, random.Random], Command]

def _visit(world: World, beat: str | None) -> Visit | None:
    return None if beat is None else world.content.visit_by_id.get(beat)


def serve_targets(state: State, library: Library, world: World) -> list[Visit]:
    """The diagnosis visits that can be served now: the one at the counter, then the open commissions not yet owed."""
    owed = {o.visit for o in state.ledger if o.promised}
    ids = [b for b in (counter(state, world), *(o.visit for o in state.ledger if not o.promised)) if b not in (None, *owed)]
    found = [v for i in dict.fromkeys(ids) if (v := _visit(world, i)) is not None and v.kind == "diagnosis"]
    return [v for v in found if v.case in library.cases]


def term_picks(state: State, world: World) -> list[Terms]:
    """A `Terms` per term offered now, for each commission asking terms."""
    return [Terms(o.visit, t.id) for o in state.ledger for t in terms_offered(state, world, o)]


def _answers(library: Library, visit: Visit) -> Iterator[Serve]:
    case = library.cases[visit.case or ""]
    return (Serve(visit.id, c.id, r.id) for c in case.conditions for r in case.remedies)


def every_command(state: State, library: Library, world: World) -> Iterator[Command]:
    """Every command worth trying from `state`, the ones most likely accepted first, ending in `EndSlot`."""
    beat = counter(state, world)
    if beat is not None:
        yield Next()
        yield Trade(beat)
    yield from picks(state, library, world)
    yield from term_picks(state, world)
    for visit in serve_targets(state, library, world):
        yield from _answers(library, visit)
    yield from (SetAside(o.visit) for o in state.ledger if o.owes is not None)
    yield from threads(state, library, world, holding_only=False)
    yield from (Make(r.id) for r in world.content.recipes)
    yield from (Make(r.id, o.visit) for r in world.content.recipes for o in state.ledger if o.owes == r.makes)
    yield from (Source(s.id) for s in world.content.sourcing)
    yield Wait(1)
    yield from (WaitFor(w) for w in wait_targets(world))
    yield EndSlot()


def _guided(state: State, library: Library, world: World, rng: random.Random, obliging: bool, promising: bool = False) -> Serve | None:
    """The answer to the guided First's visit while it is at the counter: the page offers nothing else there (the engine
    refuses the rest, `counter/guided/__init__.py`)."""
    visit = _visit(world, guided_open(state, world))
    return None if visit is None or visit.case not in library.cases else _serve(library, visit, rng, obliging, promising)


@asking_first
def random_player(state: State, library: Library, world: World, rng: random.Random) -> Command:
    if (guided := _guided(state, library, world, rng, False)) is not None:
        return guided
    beat = counter(state, world)
    targets = serve_targets(state, library, world)
    kinds: dict[str, int] = {"end_slot": 3, "wait": 1, "wait_for": 1, "make": 1, "source": 1}
    if beat is not None:
        kinds |= {"next": 4, "trade": 2, "decline": 1}
    if targets:
        kinds["serve"] = 5
    if picks(state, library, world):
        kinds["choose"] = 5
    if term_picks(state, world):
        kinds["terms"] = 5
    if state.ledger:
        kinds["set_aside"] = 3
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
            return rng.choice(picks(state, library, world))
        case "terms":
            return rng.choice(term_picks(state, world))
        case "make":
            return _random_make(state, world, rng)
        case "set_aside":
            return SetAside(rng.choice(state.ledger).visit)
        case "source":
            here = [o.sourcing for o in offers(state, world)] or list(world.content.sourcing)
            return Source(rng.choice(here).id) if here else EndSlot()
        case "thread":
            return rng.choice(rings)
        case "wait":
            return Wait(rng.randint(1, 5))
        case "wait_for":
            return WaitFor(rng.choice(wait_targets(world)))
        case _:
            return EndSlot()


def _random_make(state: State, world: World, rng: random.Random) -> Command:
    """A make of any recipe, set aside for any commission owed what it makes, or for none."""
    if not world.content.recipes:
        return EndSlot()
    recipe = rng.choice(world.content.recipes)
    owed = [o.visit for o in state.ledger if o.owes == recipe.makes and not o.set_aside]
    return Make(recipe.id, rng.choice([None, *owed]))


def for_whom(owing: list[Open], obliging: bool) -> Open:
    """Which of the promises `owing` (in ledger order) a scarce remedy goes to: the one due soonest, or for an obliging
    player the one made first."""
    return owing[0] if obliging else min(owing, key=lambda o: o.due)


def _owed_work(state: State, library: Library, world: World, avoid: frozenset[str], obliging: bool, delays: bool) -> Command | None:
    """A holding threading or renewal the night allows now, else a remedy on the shelf set aside for a promise (`for_whom`),
    else a make `make` would accept now of a remedy owed and not held, set aside for its promise, or of a want
    holding the slot; none of them for a
    visit in `avoid`. With `delays`, a remedy held or made for a commission is set aside only on its due day (till then not lacking)."""
    listed = (*night_work(state, world), *release_work(state, world), *call_work(state, world), *forget_work(state, world))
    ready = {w.visit for w in listed if w.refused is None} - avoid
    ready |= {r.ring for r in renewals(state, world) if r.refused is None}
    thread = next((t for t in threads(state, library, world, holding_only=True)
                   if (t.ring if isinstance(t, Renew) else t.visit) in ready), None)
    if thread is not None:
        return thread
    owing = [o for o in state.ledger if o.owes is not None and not o.set_aside and o.visit not in avoid]
    held = [o for o in owing if state.held(o.owes or "") > 0]
    due = [o for o in held if not delays or o.due <= state.day]
    if due:
        return SetAside(for_whom(due, obliging).visit)
    lacking = {o.owes for o in owing if o not in held}
    recipe = next((r for r in makeable(state, world) if r.makes in lacking or r.id in wanted_now(state, world)), None)
    needed = {x for o in state.ledger if o.calls is not None and o.visit not in avoid
              for x in calling_needs(world, o.calls) if state.held(x) == 0}
    if recipe is None:
        return source_for(state, world, lacking, needed)
    promised = [o for o in owing if o.owes == recipe.makes]
    return Make(recipe.id, for_whom(promised, obliging).visit if promised and not delays else None)


def source_for(state: State, world: World, lacking: set[str | None], needed: set[str]) -> Source | None:
    """A sourcing `source` would accept now that brings an input of a recipe making a remedy in `lacking`, or an
    ingredient in `needed` (one an owed calling back's bottle uses up)."""
    wanted = needed | {x for m in lacking if m is not None and (r := recipe_for(world, m)) is not None for x, _ in r.inputs}
    found = next((s for s in sourceable(state, world) if any(x in wanted for x, _ in s.brings)), None)
    return Source(found.id) if found is not None else None


def _asked(library: Library, visit: Visit) -> Serve | None:
    """A serve of `visit` with the remedy it asks for, from a condition the grimoire says it treats: the one whose reply
    meets the request, or, for an ordinary customer none of whose replies does (they asked for the right remedy), the
    one that meets the real problem."""
    case = library.cases[visit.case or ""]
    pool = library.content.customers
    right = pool is not None and visit.id in pool.visits and all(r.meets != "request" for r in visit.on_outcome.values())
    meets = "real_problem" if right else "request"
    return next((Serve(visit.id, c, r) for c, remedies in case.treats.items() for r in remedies
                 if (reply := visit.on_outcome.get(case.remedy(r).outcome)) is not None and reply.meets == meets), None)


def _serve(library: Library, visit: Visit, rng: random.Random, obliging: bool, promising: bool = False) -> Serve:
    asked = _asked(library, visit) if obliging and not promising else None
    if asked is not None:
        return asked
    answer = rng.choice(winners(library.cases[visit.case or ""]))
    return Serve(visit.id, answer.condition, answer.remedy)


def payable(state: State, world: World, choose: Command) -> bool:
    if not isinstance(choose, Choose):
        return True
    reply = (v.on_outcome.get(choose.pick) if (v := _visit(world, choose.visit)) else None)
    n = world.forgettings[reply.forgets].fewest if reply is not None and reply.forgets is not None else 0
    return len(memories_at_stake(state, n)) >= n


def ring_horizon(state: State, world: World) -> int:
    """The last day a wait may arrive on without leaving a hanging ring unrenewed: the earliest day a ring still on the
    wall gives way (a ring with no due date never does)."""
    lasts = (last for h in state.wall if (last := holds_through(world, h)) is not None and last >= state.day)
    return min(lasts, default=state.day + 10**6)


@dataclass(frozen=True)
class _Plan:
    """What the working player chooses from a state before it draws from the run's `rng`: a command outright, else a
    visit to serve (`_serve` may draw the answer), else commands to draw one of, else the waits it may draw one of a
    quarter of the time, unless a remedy it owes is lacking."""
    command: Command | None = None
    serve: Visit | None = None
    choices: tuple[Command, ...] = ()
    later: tuple[Waitable, ...] = ()
    lacking: bool = False


_plans_of: list[tuple[State, World, Library, dict[tuple[frozenset[str], bool, bool], _Plan]]] = []


def _plan(state: State, library: Library, world: World, avoid: frozenset[str], obliging: bool, delays: bool) -> _Plan:
    """`_planned`, kept for the state asked about last: a step asks the same state once per retry, and only the draws
    differ between them."""
    if not _plans_of or _plans_of[0][0] is not state or _plans_of[0][1] is not world or _plans_of[0][2] is not library:
        _plans_of[:] = [(state, world, library, {})]
    kept = _plans_of[0][3]
    if (avoid, obliging, delays) not in kept:
        kept[avoid, obliging, delays] = _planned(state, library, world, avoid, obliging, delays)
    return kept[avoid, obliging, delays]


def _planned(state: State, library: Library, world: World, avoid: frozenset[str], obliging: bool, delays: bool) -> _Plan:
    work = _owed_work(state, library, world, avoid, obliging, delays)
    if work is not None:
        return _Plan(command=work)
    targets = [v for v in serve_targets(state, library, world) if v.id not in avoid]
    if targets:
        return _Plan(serve=targets[0])
    choices = term_picks(state, world) or [c for c in picks(state, library, world) if payable(state, world, c)]
    if choices:
        return _Plan(choices=tuple(choices))
    beat = counter(state, world)
    if beat is not None:
        visit = _visit(world, beat)
        trade = visit is not None and visit.kind == "trade" and state.hours_left >= TRADE_HOURS
        return _Plan(command=Trade(beat) if trade else Next())
    night = (*night_work(state, world), *release_work(state, world), *call_work(state, world), *forget_work(state, world))
    if any(w.visit not in avoid for w in night) or renewals(state, world):
        return _Plan(command=EndSlot())  # a wait would give up the nights the owed threading or renewal needs
    later = tuple(w for w in waits(state, world) if arrival(state, world, w) <= ring_horizon(state, world))
    lacking = any(o.owes is not None and not o.set_aside and o.visit not in avoid and state.held(o.owes) == 0 for o in state.ledger)
    return _Plan(later=later, lacking=lacking)  # lacking: a wait would give up the afternoon that sources it


def working_player(state: State, library: Library, world: World, rng: random.Random, obliging: bool,
                   avoid: frozenset[str] = frozenset(), delays: bool = False, promising: bool = False) -> Command:
    """The `diligent` (or `obliging`) player's choice, leaving alone every visit in `avoid`: never served, handed over
    or threaded, and let go when it is at the counter."""
    if (guided := _guided(state, library, world, rng, obliging, promising)) is not None:
        return guided
    plan = _plan(state, library, world, avoid, obliging, delays)
    if plan.command is not None:
        return plan.command
    if plan.serve is not None:
        return _serve(library, plan.serve, rng, obliging, promising)
    if plan.choices:
        return rng.choice(plan.choices)
    if not (plan.later and rng.random() < 0.25):
        return EndSlot()
    if plan.lacking:
        return EndSlot()
    drawn = rng.choice(plan.later)
    return EndSlot() if drawn.preview is None else WaitFor(drawn.id)


@asking_first
def diligent_player(state: State, library: Library, world: World, rng: random.Random) -> Command:
    return heeding_price(state, world, working_player(state, library, world, rng, obliging=False))


@asking_first
def obliging_player(state: State, library: Library, world: World, rng: random.Random) -> Command:
    return working_player(state, library, world, rng, obliging=True)


@asking_first
def promising_player(state: State, library: Library, world: World, rng: random.Random) -> Command:
    """`obliging`, but serving each visit for its real problem, so it says yes to every promise offered."""
    return working_player(state, library, world, rng, obliging=True, promising=True)


PLAYERS: dict[str, Player] = {"random": random_player, "diligent": diligent_player, "obliging": obliging_player}
