"""The vignettes' repeat readout (`sim/sitting.py`, `Readout.repeats`): a player who sits an hour in every front-room
slot that offers it breaks no invariant, and the readout counts per season the waits sat and the ones that said a
vignette already said that season; and the check that a line plays once a day (`sim/showings.py`) goes red on a planted
repeat, and stays quiet on the shipped day one."""
from dataclasses import replace

from gotobeds_app.engine import EndSlot, Idle, Make, Next, Serve, Slot, State, Wait, World, apply, new_game
from gotobeds_app.sim import play
from gotobeds_app.sim.main import plain_pools
from gotobeds_app.sim.readout import Readout
from gotobeds_app.sim.showings import Showings
from gotobeds_app.sim.sitting import Sitter
from gotobeds_app.sim.violation import Violation
from tests.sim_contract.lib import day_one_world, library

EARLY = 20
"""A day into the thaw: the run reaches the first year's first two seasons without playing the whole year."""


def test_the_sitter_sits_once_in_each_slot_that_offers_it_and_breaks_nothing():
    run = play(library(), 1, "sitter", EARLY, using=Sitter())
    assert run.failures == ()
    sits = [c for c in run.log if isinstance(c, Wait)]
    assert sits and set(run.readout.sat) == {"winter", "thaw"}
    assert sum(len(v) for v in run.readout.sat.values()) == len(sits)
    assert all(rep == 0 for _, rep in run.readout.repeats().values()), "the shipped bags come round slower than this"


def test_the_readout_counts_a_vignette_said_twice_in_one_season_as_a_repeat():
    world = library().world()
    idle = world.content.idle
    assert idle is not None
    tiny = Idle(idle.off_one_in, (idle.pool(False, None)[0], idle.pool(True, None)[0]), "draft")
    one = replace(world, content=replace(world.content, idle=tiny))
    state = State(seed=1, day=1, slot=Slot.AFTERNOON, hours_left=4, turn=0)
    readout = Readout()
    for _ in range(3):
        readout.record(state, replace(state, hours_left=3), one, Wait(1))
    assert readout.repeats() == {"winter": (3, 2)}


def test_the_pools_printed_beside_it_count_the_season_s_own_and_the_all_year_vignettes():
    idle = library().content.idle
    assert idle is not None
    pools = plain_pools(library())
    assert set(pools) == {s.id for s in library().calendar.seasons}
    assert pools["winter"] == sum(1 for v in idle.vignettes if not v.off and v.season in (None, "winter"))


LABEL, BACK = "sleep_tea_label", "bryony_back_for_tea"


def _day_one(world: World) -> list[list[Violation]]:
    """What recording each state of day one's guided route (the serve with the label straight after it, the make, the
    label read, Bryony's return in the afternoon) finds."""
    state, showings, found = new_game(1, world), Showings(), list[list[Violation]]()
    for command in (Serve("bryony_gran_tired", "bryony_sleepless", "sleep_tea"), Make("sleep_tea"), Next(), EndSlot()):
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
