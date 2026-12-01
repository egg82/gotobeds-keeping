"""Seeded players: each picks one command from what the state allows. `random` wanders (and may try what is refused);
`diligent` hands over what it owes, makes what it owes and lacks, serves every commission with a winning answer, then
lets the day go."""

import random
from collections.abc import Callable, Iterator

from gotobeds_app.content import Library
from gotobeds_app.engine import (
    TRADE_HOURS, Command, EndSlot, HandOver, Make, Next, Serve, State, Trade, Visit, Wait, WaitFor, World, counter, makeable,
    waitable,
)
from gotobeds_app.minigames.diagnosis import winners

Player = Callable[[State, Library, World, random.Random], Command]


def _visit(world: World, beat: str | None) -> Visit | None:
    return next((v for v in world.content.visits if v.id == beat), None)


def serve_targets(state: State, library: Library, world: World) -> list[Visit]:
    """The diagnosis visits that can be served now: the one at the counter, then the open commissions not yet owed."""
    ids = [b for b in (counter(state, world), *(o.visit for o in state.ledger if o.owes is None)) if b is not None]
    found = [v for i in dict.fromkeys(ids) if (v := _visit(world, i)) is not None and v.kind == "diagnosis"]
    return [v for v in found if v.case in library.cases]


def _answers(library: Library, visit: Visit) -> Iterator[Serve]:
    case = library.cases[visit.case or ""]
    return (Serve(visit.id, c.id, r.id) for c in case.conditions for r in case.remedies)


def every_command(state: State, library: Library, world: World) -> Iterator[Command]:
    """Every command worth trying from `state`, the ones most likely accepted first, ending in `EndSlot`."""
    beat = counter(state, world)
    if beat is not None:
        yield Next()
        yield Trade(beat)
    for visit in serve_targets(state, library, world):
        yield from _answers(library, visit)
    yield from (HandOver(o.visit) for o in state.ledger if o.owes is not None)
    yield from (Make(r.id) for r in world.content.recipes)
    yield Wait(1)
    yield from (WaitFor(w.id) for w in waitable(state, world))
    yield EndSlot()


def random_player(state: State, library: Library, world: World, rng: random.Random) -> Command:
    beat = counter(state, world)
    targets = serve_targets(state, library, world)
    kinds: dict[str, int] = {"end_slot": 3, "wait": 1, "wait_for": 1, "make": 1}
    if beat is not None:
        kinds |= {"next": 4, "trade": 2}
    if targets:
        kinds["serve"] = 5
    if state.ledger:
        kinds["hand_over"] = 3
    kind = rng.choices(list(kinds), list(kinds.values()))[0]
    match kind:
        case "next":
            return Next()
        case "trade":
            return Trade(beat or "")
        case "serve":
            return rng.choice(list(_answers(library, rng.choice(targets))))
        case "make":
            return Make(rng.choice(world.content.recipes).id) if world.content.recipes else EndSlot()
        case "hand_over":
            return HandOver(rng.choice(state.ledger).visit)
        case "wait":
            return Wait(rng.randint(1, 5))
        case "wait_for":
            return WaitFor(rng.choice(waitable(state, world)).id)
        case _:
            return EndSlot()


def _owed_work(state: State, world: World) -> Command | None:
    """A hand-over the shop can make now, else a make of a remedy owed and not held that `make` would accept now."""
    owing = [o for o in state.ledger if o.owes is not None]
    handable = next((o for o in owing if state.held(o.owes or "") > 0), None)
    if handable is not None:
        return HandOver(handable.visit)
    lacking = {o.owes for o in owing if state.held(o.owes or "") == 0}
    recipe = next((r for r in makeable(state, world) if r.makes in lacking), None)
    return Make(recipe.id) if recipe is not None else None


def diligent_player(state: State, library: Library, world: World, rng: random.Random) -> Command:
    work = _owed_work(state, world)
    if work is not None:
        return work
    targets = serve_targets(state, library, world)
    if targets:
        answer = rng.choice(winners(library.cases[targets[0].case or ""]))
        return Serve(targets[0].id, answer.condition, answer.remedy)
    beat = counter(state, world)
    if beat is not None:
        visit = _visit(world, beat)
        return Trade(beat) if visit is not None and visit.kind == "trade" and state.hours_left >= TRADE_HOURS else Next()
    waits = [w for w in waitable(state, world) if w.preview is not None]
    return WaitFor(rng.choice(waits).id) if waits and rng.random() < 0.25 else EndSlot()


PLAYERS: dict[str, Player] = {"random": random_player, "diligent": diligent_player}
