"""The pacing readout (`sim/story/pacing.py`): the hours by season and kind of command add up to the run's hours, once at the
model's prices and once at what real play measured (`sim/story/measured.py`), and the two are never blended. A kind real play has
not measured prints as unpriced in the measured columns and adds nothing to the measured total. Printed as `sim.hours_kind`
lines per policy, never a failure."""
from dataclasses import replace

import pytest

from gotobeds_app.engine import EndSlot, HandOver, Next, Serve, Slot, State, Wait
from gotobeds_app.services import shipped
from gotobeds_app.sim.story.measured import MEASURED, MIN_N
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


def _walk(*extra: HandOver | Next) -> Readout:
    out = Readout()
    for command in (Serve(CUSTOMER, "", ""), Serve(STORY, "", ""), Wait(1), EndSlot(), *extra):
        out.record(BEFORE, replace(BEFORE, turn=1), WORLD, command)
    return out


def _run(out: Readout) -> Run:
    return Run(1, "p", 41, BEFORE, (), (), out, 0)


def test_the_model_kinds_sum_to_the_run_total_and_the_customer_kinds_to_the_customer_hours() -> None:
    out = _walk()
    assert out.minutes == MINUTES["serve"] * 2 + MINUTES["wait"] + MINUTES["end_slot"] > 0
    assert out.pacing.total() == out.minutes
    assert out.pacing.customer_total() == out.customer_minutes == MINUTES["serve"]
    kinds = {kind for _, kind in out.pacing.commands}
    assert {"customer_serve", "serve", "wait", "end_slot"} <= kinds


def test_the_measured_kinds_sum_to_the_measured_total_on_their_own() -> None:
    out = _walk()
    expected = MEASURED["serve"].median * 2 + MEASURED["wait"].median + MEASURED["end_slot"].median
    assert out.measured_minutes == pytest.approx(expected) and expected > 0
    assert out.pacing.measured_total() == pytest.approx(out.measured_minutes)
    assert out.measured_minutes != out.minutes, "the two totals use different prices"


def test_a_kind_dropped_from_the_readout_breaks_each_sum() -> None:
    out = _walk()
    dropped = Pacing(model=out.pacing.model.copy(), measured=out.pacing.measured.copy(), commands=out.pacing.commands.copy())
    del dropped.model[next(k for k in dropped.model if k[1] == "serve")]
    del dropped.measured[next(k for k in dropped.measured if k[1] == "serve")]
    assert dropped.total() != out.minutes
    assert dropped.measured_total() != pytest.approx(out.measured_minutes)


def test_the_reach_rows_add_up_per_total_and_over_the_runs() -> None:
    reach = Reach()
    for _ in range(2):
        reach.add(_run(_walk()))
    rows = reach.pacing_rows()
    kinds = [r for r in rows if r["kind"] != "total"]
    total = [r for r in rows if r["kind"] == "total"]
    hours, measured = reach.hours(), reach.measured_hours()
    assert hours is not None and measured is not None and len(total) == 1
    assert sum(float(r["hours_model"]) for r in kinds) == pytest.approx(float(total[0]["hours_model"]), abs=0.02)
    assert float(total[0]["hours_model"]) == pytest.approx(hours[1], abs=0.05)
    assert sum(float(r["hours_measured"]) for r in kinds if r["source"] == "measured") == pytest.approx(
        float(total[0]["hours_measured"]), abs=0.02)
    assert float(total[0]["hours_measured"]) == pytest.approx(measured, abs=0.05)
    assert total[0]["unpriced_kinds"] == 0 and reach.unpriced_kinds() == 0


def test_the_measured_total_never_includes_a_kind_priced_only_by_the_model() -> None:
    assert MINUTES["let_go"] > 0 and "let_go" not in MEASURED, "let_go has a model price and no measurement"
    out = _walk(Next())
    assert out.unmeasured == {"let_go": 1}
    assert out.minutes > _walk().minutes, "the model total takes the let-go"
    assert out.measured_minutes == pytest.approx(_walk().measured_minutes), "the measured total does not"
    reach = Reach()
    reach.add(_run(out))
    total = next(r for r in reach.pacing_rows() if r["kind"] == "total")
    assert total["unpriced_kinds"] == 1 and reach.unpriced_kinds() == 1
    assert total["hours_measured"] == pytest.approx(out.measured_minutes / 60, abs=0.01)


def test_a_kind_with_too_few_observations_prints_as_unpriced_in_the_measured_columns() -> None:
    assert all(m.n >= MIN_N for m in MEASURED.values()), "a measured kind has at least MIN_N commands behind it"
    assert "hand_over" not in MEASURED and "hand_over" in MINUTES
    out = _walk(HandOver(STORY))
    reach = Reach()
    reach.add(_run(out))
    rows = {r["kind"]: r for r in reach.pacing_rows()}
    hand = rows["hand_over"]
    assert (hand["source"], hand["hours_measured"]) == ("model", "unpriced") and "n" not in hand
    assert hand["hours_model"] == pytest.approx(MINUTES["hand_over"] / 60, abs=0.01)
    served = rows["customer_serve"]
    assert (served["source"], served["n"], served["median"]) == ("measured", MEASURED["serve"].n, MEASURED["serve"].median)
    assert served["iqr"] == f"{MEASURED['serve'].q1:g}-{MEASURED['serve'].q3:g}"


def test_next_is_kinded_by_what_it_did() -> None:
    out = Readout()
    out.record(BEFORE, BEFORE, WORLD, Next())
    assert [k for _, k in out.pacing.commands] == ["let_go"]
