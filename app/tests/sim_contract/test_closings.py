"""The vignettes' repeat readout (`Readout.repeats`): a run counts per season the slots that closed on a vignette and
the ones that said a vignette already said that season; the ordinary customers' (`Readout.customer_shares`), which
prints each season's share of repeats beside `REPEAT_TARGET` and whether it is over, never failing (#429); and the check that a line plays once a day (`sim/showings.py`) goes red on a planted
repeat, and stays quiet on the shipped day one."""
import logging
from dataclasses import replace

import pytest

from gotobeds_app.engine import EndSlot, Idle, Make, Next, Serve, Slot, State, World, apply, closing, new_game
from gotobeds_app.sim import play
from gotobeds_app.sim.main import plain_pools
from gotobeds_app.sim.readout import REPEAT_TARGET, Readout
from gotobeds_app.sim.report import print_customers
from gotobeds_app.sim.run import Run
from gotobeds_app.sim.showings import Showings
from gotobeds_app.sim.violation import Violation
from tests.sim_contract.lib import day_one_world, library

EARLY = 20
"""A day into the thaw: the run reaches the first year's first two seasons without playing the whole year."""


def test_a_run_counts_each_slot_it_ends_on_a_vignette():
    run = play(library(), 1, "obliging", EARLY)
    world = library().world()
    state, closed = new_game(1, world), 0
    for command in run.log:
        closed += isinstance(command, EndSlot) and closing(state, world) is not None
        state = apply(state, command, world)
    assert closed and set(run.readout.closed) == {"winter", "thaw"}
    assert sum(len(v) for v in run.readout.closed.values()) == closed
    assert all(rep == 0 for _, rep in run.readout.repeats().values()), "the shipped bags come round slower than this"


def test_the_readout_counts_a_vignette_said_twice_in_one_season_as_a_repeat():
    world = library().world()
    idle = world.content.idle
    assert idle is not None
    tiny = Idle(idle.off_one_in, (idle.pool(False, None)[0], idle.pool(True, None)[0]), "draft")
    one = replace(world, content=replace(world.content, idle=tiny))
    state = State(seed=1, day=1, slot=Slot.AFTERNOON, hours_left=4, turn=0)  # nothing in it: done
    readout = Readout()
    for _ in range(3):
        readout.record(state, replace(state, slot=Slot.NIGHT), one, EndSlot())
    assert readout.repeats() == {"winter": (3, 2)}


def test_the_pools_printed_beside_it_count_the_season_s_own_and_the_all_year_vignettes():
    idle = library().content.idle
    assert idle is not None
    pools = plain_pools(library())
    assert set(pools) == {s.id for s in library().calendar.seasons}
    assert pools["winter"] == sum(1 for v in idle.vignettes if not v.off and v.season in (None, "winter"))



def _came(came: dict[str, list[str]]) -> Readout:
    readout = Readout()
    readout.came.update(came)
    return readout


def test_the_customers_share_is_the_season_s_repeats_over_those_who_came_and_at_the_target_is_not_over():
    assert REPEAT_TARGET == 0.25
    assert _came({"thaw": ["hob_a", "ivy_b", "hob_c", "hob_a"]}).customer_shares() == {"thaw": (4, 1, 0.25, False)}


def test_a_season_past_the_customers_target_reads_over():
    shares = _came({"green": ["hob_a", "hob_a", "ivy_b"], "harvest": ["hob_a", "ivy_b"]}).customer_shares()
    assert shares["green"][1:] == (1, pytest.approx(1 / 3), True)
    assert shares["harvest"][1:] == (0, 0.0, False)


def test_the_customers_line_carries_the_share_the_target_and_whether_it_is_over(caplog: pytest.LogCaptureFixture):
    run = Run(1, "p", 2, State(seed=1, day=1, slot=Slot.MORNING, hours_left=4, turn=0), (), (),
              _came({"thaw": ["hob_a", "hob_a", "ivy_b"]}), 0)
    with caplog.at_level(logging.INFO, logger="gotobeds.sim"):
        print_customers(run, {"thaw": 33})
    fields = [getattr(r, "fields") for r in caplog.records if r.getMessage() == "sim.customers"]
    assert fields == [{"seed": 1, "player": "p", "season": "thaw", "came": 3, "repeats": 1, "repeat_rate": 0.33,
                       "target": 0.25, "over": True, "pool": 33}]


LABEL, BACK = "sleep_tea_label", "bryony_back_for_tea"


def _day_one(world: World) -> list[list[Violation]]:
    """What recording each state of day one's guided route (the serve with the label straight after it, the make for her, the
    label read, Bryony's return in the afternoon) finds."""
    state, showings, found = new_game(1, world), Showings(), list[list[Violation]]()
    for command in (Serve("bryony_gran_tired", "bryony_sleepless", "sleep_tea"), Make("sleep_tea", "bryony_gran_tired"), Next(), EndSlot()):
        state = apply(state, command, world)
        found.append(showings.record(state, world))
    return found


def _sharing_label_lines(world: World, repeatable: bool) -> World:
    scenes = tuple(replace(s, lines=next(x for x in world.content.scenes if x.id == LABEL).lines, repeatable=repeatable)
                   if s.id == BACK else s for s in world.content.scenes)
    return replace(world, content=replace(world.content, scenes=scenes))


def test_day_one_shows_each_line_once():
    assert _day_one(day_one_world()) == [[], [], [], []]


def test_a_scene_repeating_another_scenes_lines_the_same_day_goes_red():
    found = _day_one(_sharing_label_lines(day_one_world(), False))
    assert [len(f) for f in found] == [0, 0, 0, 2]
    assert [v.detail for v in found[3]] == [f"day 1: {line} shown by {BACK} and by {LABEL}" for line in ("sleep_tea_label", "sleep_tea_recipe")]


def test_a_repeatable_scene_may_repeat_them():
    assert _day_one(_sharing_label_lines(day_one_world(), True)) == [[], [], [], []]


def test_the_same_beat_staying_at_the_counter_is_one_showing():
    world = day_one_world()
    state = apply(apply(new_game(1, world), Serve("bryony_gran_tired", "bryony_sleepless", "sleep_tea"), world), EndSlot(), world)
    showings = Showings()
    assert showings.record(state, world) == []
    assert showings.record(apply(state, Make("sleep_tea"), world), world) == []
