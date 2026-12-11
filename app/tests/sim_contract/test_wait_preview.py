"""A wait's preview names what falls due, including the commissions that lapse in the days it passes."""

from dataclasses import replace

from gotobeds_app.engine import Open, WaitFor, apply, new_game, preview_wait
from gotobeds_app.sim.previews import check_wait
from tests.guided import past_guided
from tests.sim_contract.lib import day_one_world


def test_a_wait_previews_the_commissions_that_lapse_in_the_days_it_passes():
    world = day_one_world()
    before = replace(past_guided(new_game(1, world), world), ledger=(Open("bryony_gran_tired", 1),))
    assert preview_wait(before, world, "lady_day").arrives.day > 13
    assert [d.ref for d in preview_wait(before, world, "lady_day").due] == ["bryony_gran_tired"]
    after = apply(before, WaitFor("lady_day"), world)
    assert check_wait(before, after, preview_wait(before, world, "lady_day"), world) == []
