"""Letting a pool promise go when a squeeze forces it (`players/letting_go.py`): the obliging and careful policies issue
`LetItGo` on an ordinary customer's promise the engine says can no longer be finished by its due day, never on a patron's
or on one it can still finish; the let-go is the run's choice, so it is no miss, while a lapse it did not choose still is
(`guarantee/misses.py`); the readout counts let-gos and lapses apart, per season, and apart from both the commissions
never diagnosed and the rings that gave way (`guarantee/lapses.py`)."""

import random

from gotobeds_app.engine import EndSlot, LetItGo, Open, Slot, State, apply, recipe_for, short_between, unsourced_between
from gotobeds_app.engine.state import replace as state_with
from gotobeds_app.engine.supply.finish import finish_refusal
from gotobeds_app.sim import Readout, play
from gotobeds_app.sim.guarantee.lapses import Lapses
from gotobeds_app.sim.guarantee.misses import Misses
from gotobeds_app.sim.guarantee.pays import settled_rows
from gotobeds_app.sim.players.letting_go import let_go, squeezed
from gotobeds_app.sim.policies import load_policies, variants
from gotobeds_app.sim.policies.runs import policy_player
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


def test_the_obliging_and_careful_policies_and_the_one_that_waits_for_the_green_let_go_and_no_other() -> None:
    assert sorted(p.name for p in load_policies() if p.lets_go) == ["careful", "waits_for_the_green", "yes_to_everything"]


def test_a_pool_promise_with_no_time_left_to_make_it_is_let_go() -> None:
    state = _owing(NIGHT, Open(POOL, NIGHT.day, owes=REMEDY))
    assert finish_refusal(state, WORLD, NIGHT.day, REMEDY) is not None
    assert let_go(state, WORLD, obliging=True) == LetItGo(POOL)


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


def test_a_unit_on_the_shelf_is_no_squeeze() -> None:
    state = _owing(NIGHT, Open(POOL, NIGHT.day, owes=REMEDY), **{REMEDY: 1})
    assert squeezed(state, WORLD, obliging=True) == [] and let_go(state, WORLD, obliging=True) is None


def test_the_unit_goes_to_the_promise_ahead_and_the_other_is_squeezed() -> None:
    sooner, later = Open(PATRON, NIGHT.day, owes=REMEDY), Open(POOL, NIGHT.day + 1, owes=REMEDY)
    first_made_later_due = _owing(NIGHT, later, sooner, **{REMEDY: 1})
    assert squeezed(first_made_later_due, WORLD, obliging=True) == []
    assert squeezed(first_made_later_due, WORLD, obliging=False) == [later]


def _owed_since_a_week(entry: Open) -> tuple[Misses, State]:
    """Misses that first saw `entry` owed a week before its due night, with a source of every input offered since."""
    misses, seen = Misses(), _owing(EARLIER, entry)
    misses.record(seen, seen, WORLD, EndSlot())
    return misses, _owing(NIGHT, entry)


def test_a_let_go_the_run_chose_is_no_miss() -> None:
    misses, before = _owed_since_a_week(Open(POOL, NIGHT.day, owes=REMEDY))
    after = apply(before, LetItGo(POOL), WORLD)
    assert dict(after.results)[POOL] == "let_go"
    assert misses.record(before, after, WORLD, LetItGo(POOL)) == []
    assert (misses.offered, misses.none_offered, misses.let_go) == (0, 0, 1)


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


def test_the_readout_counts_let_gos_and_lapses_apart_per_season() -> None:
    before = _owing(NIGHT, Open(POOL, NIGHT.day, owes=REMEDY), Open(OTHER, NIGHT.day, owes=REMEDY))
    season = WORLD.calendar.facts(NIGHT.day).season or "-"
    lapses = Lapses()
    lapses.record(before, apply(before, LetItGo(POOL), WORLD), WORLD, LetItGo(POOL))
    lapses.record(before, apply(before, EndSlot(), WORLD), WORLD, EndSlot())
    assert dict(lapses.let_go) == {season: 1} and dict(lapses.lapsed) == {season: 2} and lapses.first_let_go == NIGHT.day
    rows = settled_rows([lapses, Lapses()])
    assert rows[0] == {"season": season, "runs": 2, "let_go": 1, "lapsed": 2, "undiagnosed": 0, "gave_way": 0}
    assert rows[-1]["first_week_runs"] == (1 if NIGHT.day <= 7 else 0)


def test_a_let_go_is_no_hand_over() -> None:
    before = _owing(NIGHT, Open(POOL, NIGHT.day, owes=REMEDY))
    readout = Readout()
    readout.record(before, apply(before, LetItGo(POOL), WORLD), WORLD, LetItGo(POOL))
    assert readout.hand_overs == 0 and dict(readout.lapses.let_go) == {WORLD.calendar.facts(NIGHT.day).season or "-": 1}


def test_the_readout_counts_undiagnosed_commissions_and_rings_given_way_apart_from_lapses() -> None:
    before = _owing(NIGHT, Open(POOL, NIGHT.day), Open(OTHER, NIGHT.day, owes=REMEDY))
    season = WORLD.calendar.facts(NIGHT.day).season or "-"
    lapses = Lapses()
    after = apply(before, EndSlot(), WORLD)
    assert dict(after.results)[POOL] == dict(after.results)[OTHER] == "none"
    lapses.record(before, state_with(after, released=(*after.released, ("a_ring", "lapsed"), ("b_ring", "released"))),
                  WORLD, EndSlot())
    assert dict(lapses.lapsed) == {season: 1} and dict(lapses.undiagnosed) == {season: 1}
    assert dict(lapses.gave_way) == {season: 1} and not lapses.let_go
    assert settled_rows([lapses])[0] == {"season": season, "runs": 1, "let_go": 0, "lapsed": 1, "undiagnosed": 1, "gave_way": 1}


def test_the_policy_players_carry_the_rule() -> None:
    state = _owing(NIGHT, Open(POOL, NIGHT.day, owes=REMEDY))
    policies = {p.name: p for p in load_policies()}
    chosen = {name: policy_player(WORLD, policies[name], variants(WORLD, policies[name])[0], 1)(state, LIB, WORLD, random.Random(1))
              for name in ("careful", "yes_to_everything", "works_hard")}
    assert chosen["careful"] == chosen["yes_to_everything"] == LetItGo(POOL) != chosen["works_hard"]
