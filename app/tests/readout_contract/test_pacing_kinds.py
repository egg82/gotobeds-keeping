"""The pacing readout (`sim/story/pacing.py`): the hours by season and kind of command add up to the run's estimated
hours, and the customer kinds to its customer hours, so a kind cannot be dropped silently. Printed as `sim.hours_kind`
lines per policy, never a failure."""
from dataclasses import replace

from gotobeds_app.engine import EndSlot, Next, Serve, Slot, State, Wait
from gotobeds_app.services import shipped
from gotobeds_app.sim.readout import MINUTES, Readout
from gotobeds_app.sim.run import Run
from gotobeds_app.sim.story.pacing import Pacing
from gotobeds_app.sim.story.reach import Reach

WORLD = shipped().world()
PLAYED = next(iter(WORLD.content.played_by_day))
POOL = WORLD.content.customers
assert POOL is not None
CUSTOMER = next(iter(POOL.visits))
STORY = next(v.id for v in WORLD.content.visits if v.id not in POOL.visits)
BEFORE = State(seed=1, day=PLAYED, slot=Slot.MORNING, hours_left=6, turn=0)


def _walk() -> Readout:
    out = Readout()
    for command in (Serve(CUSTOMER, "", ""), Serve(STORY, "", ""), Wait(1), EndSlot()):
        out.record(BEFORE, replace(BEFORE, turn=1), WORLD, command)
    return out


def test_the_kinds_sum_to_the_run_total_and_the_customer_kinds_to_the_customer_hours() -> None:
    out = _walk()
    assert out.minutes == MINUTES["serve"] * 2 > 0
    assert out.pacing.total() == out.minutes
    assert out.pacing.customer_total() == out.customer_minutes == MINUTES["serve"]
    kinds = {kind for _, kind in out.pacing.commands}
    assert {"customer_serve", "serve", "wait", "end_slot"} <= kinds, "a kind priced at nothing still shows"


def test_a_kind_dropped_from_the_readout_breaks_the_sum() -> None:
    out = _walk()
    dropped = Pacing(minutes=out.pacing.minutes.copy(), commands=out.pacing.commands.copy())
    del dropped.minutes[next(k for k in dropped.minutes if k[1] == "serve")]
    assert dropped.total() != out.minutes


def test_the_reach_rows_add_up_per_season_and_over_the_runs() -> None:
    reach = Reach()
    for _ in range(2):
        reach.add(Run(1, "p", 41, BEFORE, (), (), _walk(), 0))
    rows = reach.pacing_rows()
    kinds = [r for r in rows if r["kind"] != "total"]
    total = [r for r in rows if r["kind"] == "total"]
    hours = reach.hours()
    assert hours is not None
    assert sum(float(r["hours"]) for r in kinds) == sum(float(r["hours"]) for r in total) == hours[1]
    assert len(total) == 1 and {r["season"] for r in rows} == {total[0]["season"]}


def test_next_is_priced_by_what_it_did() -> None:
    out = Readout()
    out.record(BEFORE, BEFORE, WORLD, Next())
    assert out.pacing.total() == out.minutes == MINUTES["let_go"]
