"""Each ending's target reach (`reach` on its row, `light_reach` on the endings) is data, and the simulator reads out how
often a policy's runs reach each ending beside the target of the row it aims at (`sim/story/reach.py`), a readout that
never fails."""
from dataclasses import replace
from typing import Any

import pytest

from gotobeds_app.engine import ContentFormatError, Reached, endings_from_data, new_game
from gotobeds_app.sim import Readout, Run
from gotobeds_app.sim.story.reach import Reach
from tests.ending_contract.build import ENDINGS, world


def _first(**extra: Any) -> dict[str, Any]:
    first, *rest = ENDINGS["endings"]
    return {**ENDINGS, "endings": [{**first, **extra}, *rest]}


def test_reach_is_a_percent_or_null_and_defaults_to_no_target():
    endings = endings_from_data({**_first(reach=15), "light_reach": 2})
    assert endings.endings[0].reach == 15 and endings.light_reach == 2
    assert endings.endings[1].reach is None
    assert endings_from_data(_first(reach=None)).endings[0].reach is None


@pytest.mark.parametrize("value", [-1, 101, "common", 1.5])
def test_reach_out_of_range_or_not_a_whole_percent_is_refused(value: Any):
    with pytest.raises(ContentFormatError) as e:
        endings_from_data(_first(reach=value))
    assert e.value.where == "endings[0].reach"


def test_an_exempt_ending_has_no_target_and_is_refused_one():
    assert endings_from_data(_first(exempt=True)).endings[0].exempt
    assert not endings_from_data(_first()).endings[0].exempt
    with pytest.raises(ContentFormatError) as e:
        endings_from_data(_first(exempt=True, reach=15))
    assert e.value.where == "endings[0].reach"


def _run(ending: str | None, colouring: str = "sleep") -> Run:
    w = world()
    state = new_game(1, w)
    reached = None if ending is None else Reached(ending, "patron", colouring, None)
    return Run(1, "p", 2, replace(state, ending=reached), (), (), Readout(), 0)


def _tally() -> tuple[Reach, str, str]:
    w = world(_first(reach=15))
    endings = w.content.endings
    assert endings is not None
    first, second = endings.endings[0].id, endings.endings[1].id
    reach = Reach()
    for run in (_run(first), _run(first, "light"), _run(second), _run(None)):
        reach.add(run)
    return reach, first, second


def test_the_readout_counts_each_ending_and_the_light_version_over_every_run():
    reach, first, second = _tally()
    w = world(_first(reach=15))
    endings = w.content.endings
    assert endings is not None
    rows = {e: (target, measured) for e, target, measured in reach.rows(w, first, False)}
    assert rows[first] == (15, 50.0) and rows[second] == (None, 25.0) and rows["light"] == (None, 25.0)
    assert len(rows) == len(endings.endings) + 1


def test_only_the_row_aimed_at_carries_its_target_and_the_light_version_its_own_when_held_against_the_policy():
    reach, first, second = _tally()
    w = world(_first(reach=15))
    assert {e: t for e, t, _ in reach.rows(w, second, False)}[first] is None
    assert {e: t for e, t, _ in reach.rows(w, None, False)}[first] is None
    assert {e: t for e, t, _ in reach.rows(w, first, True)}["light"] is None  # the shipped fixture has no light_reach
    lit = world({**_first(reach=15), "light_reach": 10})
    assert {e: t for e, t, _ in reach.rows(lit, first, True)}["light"] == 10
    assert {e: t for e, t, _ in reach.rows(lit, first, False)}["light"] is None


def test_the_hours_readout_is_the_least_mean_and_most_of_the_runs_estimated_minutes():
    assert Reach().hours() is None
    reach = Reach()
    for minutes in (540.0, 600.0, 900.0):
        reach.add(replace(_run(None), readout=Readout(minutes=minutes)))
    assert reach.hours() == (9.0, 11.3, 15.0)


def test_the_customers_readout_is_per_season_the_mean_and_worst_of_the_runs_drawn_against_written():
    reach = Reach()
    assert reach.customers() == []
    for came, written, short in ((10, 12, 2), (12, 12, 0)):
        run = _run(None)
        run.readout.came["thaw"] = [f"v{i}" for i in range(came)]
        run.readout.written["thaw"], run.readout.short["thaw"] = written, short
        reach.add(run)
    assert reach.customers() == [{"season": "thaw", "runs": 2, "drawn": 11.0, "drawn_least": 10, "written": 12.0, "short": 1.0,
                                  "short_most": 2, "repeats_most": 0, "villagers": 0.0, "spread": 0.0, "spread_most": 0, "spread_clear": 0.0}]
