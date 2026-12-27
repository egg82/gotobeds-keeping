"""Letting a pool promise go when a squeeze forces it (`players/letting_go.py`): the obliging and careful policies issue
`LetItGo` on an ordinary customer's promise the engine says can no longer be finished by its due day, never on a patron's
or on one it can still finish; the let-go is the run's choice, so it is no miss, while a lapse it did not choose still is
(`guarantee/misses.py`); the readout counts let-gos and lapses apart, per season, and apart from both the commissions
never diagnosed and the rings that gave way (`guarantee/lapses.py`)."""


from gotobeds_app.engine import EndSlot, LetItGo, Open, Slot, State, apply, recipe_for, short_between, unsourced_between
from gotobeds_app.engine.state import replace as state_with
from gotobeds_app.engine.supply.finish import finish_refusal
from gotobeds_app.sim import play
from gotobeds_app.sim.guarantee.misses import Misses
from gotobeds_app.sim.players.letting_go import let_go, squeezed
from gotobeds_app.sim.run import steps
from tests.sim_contract.lib import library

LIB = library()
WORLD = LIB.world()
CUSTOMERS = WORLD.content.customers.visits if WORLD.content.customers is not None else frozenset[str]()
POOL, OTHER = sorted(CUSTOMERS)[:2]
PATRON = next(v.id for v in WORLD.content.visits if v.kind == "diagnosis" and v.id not in CUSTOMERS
              and not v.guided)
RUN = play(LIB, 1, "diligent", 40, checked=False)
MORNING = next(b for b, _ in steps(RUN, WORLD) if b.day > 14 and b.slot is Slot.MORNING and b.hours_left > 0)
NIGHT = next(b for b, _ in steps(RUN, WORLD) if b.day > 14 and b.slot is Slot.NIGHT)
EARLIER = [b for b, _ in steps(RUN, WORLD) if b.day <= NIGHT.day - 7][-1]
REMEDY = next(r.makes for r in WORLD.content.recipes if r.inputs and not short_between(WORLD, r.makes, EARLIER.day, NIGHT.day)
              and not unsourced_between(WORLD, r.makes, EARLIER.day, NIGHT.day))


def _owing(state: State, *entries: Open, **stock: int) -> State:
    return state_with(state, ledger=entries, stock=tuple(sorted(stock.items())), coming=())


def test_a_patron_is_never_let_go_by_the_rule() -> None:
    state = _owing(NIGHT, Open(PATRON, NIGHT.day, owes=REMEDY))
    assert squeezed(state, WORLD, obliging=True) == [] and let_go(state, WORLD, obliging=True) is None


def test_a_pool_promise_it_can_still_make_is_kept() -> None:
    recipe = recipe_for(WORLD, REMEDY)
    assert recipe is not None
    inputs = {x: n for x, n in recipe.inputs}
    state = _owing(MORNING, Open(POOL, MORNING.day + 3, owes=REMEDY), **inputs)
    assert finish_refusal(state, WORLD, MORNING.day + 3, REMEDY) is None
    assert let_go(state, WORLD, obliging=True) is None


def _owed_since_a_week(entry: Open) -> tuple[Misses, State]:
    """Misses that first saw `entry` owed a week before its due night, with a source of every input offered since."""
    misses, seen = Misses(), _owing(EARLIER, entry)
    misses.record(seen, seen, WORLD, EndSlot())
    return misses, _owing(NIGHT, entry)


def test_a_lapse_the_run_did_not_choose_is_still_a_miss() -> None:
    misses, before = _owed_since_a_week(Open(POOL, NIGHT.day, owes=REMEDY))
    after = apply(before, EndSlot(), WORLD)
    assert dict(after.results)[POOL] == "none"
    assert misses.record(before, after, WORLD, EndSlot()) == []
    assert (misses.offered, misses.none_offered, misses.let_go) == (1, 0, 0)


def test_a_let_go_with_no_source_offered_is_still_the_shops_failure() -> None:
    misses, before = Misses(), _owing(NIGHT, Open(POOL, NIGHT.day, owes="bottled_stock"))
    misses.record(before, before, WORLD, EndSlot())
    assert short_between(WORLD, "bottled_stock", NIGHT.day, NIGHT.day)
    assert misses.record(before, apply(before, LetItGo(POOL), WORLD), WORLD, LetItGo(POOL))
    assert (misses.none_offered, misses.let_go) == (1, 0)
