"""A wait's preview names what falls due, including the commissions that the beats it lets go open."""

from gotobeds_app.engine import apply, new_game, preview_wait, WaitFor
from gotobeds_app.sim.previews import check_wait
from tests.sim_contract.lib import day_one_world


def test_a_wait_previews_the_commissions_its_let_go_beats_open_and_lapse():
    world = day_one_world()
    before = new_game(1, world)
    assert preview_wait(before, world, "lady_day").arrives.day > 13
    assert [d.ref for d in preview_wait(before, world, "lady_day").due] == ["bryony_gran_tired"]
    after = apply(before, WaitFor("lady_day"), world)
    assert check_wait(before, after, preview_wait(before, world, "lady_day"), world) == []
