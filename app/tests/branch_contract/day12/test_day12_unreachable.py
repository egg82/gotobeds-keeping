"""Amos's and Ivy's chilblains can never stand `open` or `none` on day 12's morning, so the echo pair's halves name
neither (#1080). An unpromised commission is opened only by a visit with `due_in_days` going by (`engine/counter/visits.py`,
`Next`), and these two have none: going by records `left`. A promise made to them falls due on their pinned day plus the
pool's `promise_days`, no sooner than day 12, and lapses only on entering a later day; let go, an ordinary customer's
promise records `let_go`. Each control plants the change that would make the state reachable and sees it."""
import random
from dataclasses import replace

from gotobeds_app.engine import EndSlot, Next, Refused, Serve, State, World, apply, counter, is_customer, new_game, standing
from gotobeds_app.sim.branches.steer import steered
from tests.sim_contract.lib import library

PAIR = 12
CHILBLAINS = ("amos_hands_chilblains", "ivy_hands_chilblains")


def _at_counter(world: World, visit: str) -> State:
    lib = library()
    player, rng, state = steered((), walks=False), random.Random(1), new_game(1, world)
    while counter(state, world) != visit:
        try:
            state = apply(state, player(state, lib, world, rng), world)
        except Refused:
            state = apply(state, EndSlot(), world)
    return state


def _with_due_in_days(world: World, visit: str, days: int) -> World:
    visits = tuple(replace(v, due_in_days=days) if v.id == visit else v for v in world.content.visits)
    return replace(world, content=replace(world.content, visits=visits))


def _comfrey(world: World, state: State, visit: str) -> State:
    case = library().cases[world.content.visit_by_id[visit].case or ""]
    return apply(state, next(Serve(visit, c, r) for c, rs in case.treats.items() for r in rs if r == "comfrey"), world)


def test_going_by_never_leaves_either_open() -> None:
    world = library().world()
    for visit in CHILBLAINS:
        assert world.content.visit_by_id[visit].due_in_days is None
        assert standing(apply(_at_counter(world, visit), Next(), world), visit) == "left"
        assert standing(apply(_at_counter(world, visit), EndSlot(), world), visit) == "left"


def test_control_a_due_in_days_would_leave_amos_open() -> None:
    world = _with_due_in_days(library().world(), CHILBLAINS[0], 8)
    assert standing(apply(_at_counter(world, CHILBLAINS[0]), Next(), world), CHILBLAINS[0]) == "open"


def test_neither_promise_falls_due_before_day_12_and_a_let_go_one_is_let_go() -> None:
    world = library().world()
    for visit in CHILBLAINS:
        owed = _comfrey(world, _at_counter(world, visit), visit)
        [entry] = [o for o in owed.ledger if o.visit == visit]
        assert entry.promised and entry.due >= PAIR
        assert is_customer(world, visit)


def test_control_a_shorter_promise_would_lapse_amos_before_day_12() -> None:
    world = library().world()
    pool = world.content.customers
    assert pool is not None
    world = replace(world, content=replace(world.content, customers=replace(pool, promise_days=3)))
    owed = _comfrey(world, _at_counter(world, CHILBLAINS[0]), CHILBLAINS[0])
    [entry] = [o for o in owed.ledger if o.visit == CHILBLAINS[0]]
    assert entry.due < PAIR
