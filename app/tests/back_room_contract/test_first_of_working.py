"""Whether a working still waits for its first case, read from what a save already holds (`State.workings`,
`State.results`): the page walks the player through that case, whichever it is."""
from dataclasses import replace

from gotobeds_app.engine import Slot, State, first_daylight, first_release, first_working
from gotobeds_app.services import shipped

WORLD = shipped().world()


def at(**fields: object) -> State:
    return replace(State(seed=1, day=20, slot=Slot.MORNING, hours_left=3, turn=0), **fields)


def test_a_night_working_is_first_until_one_of_its_kind_is_done() -> None:
    assert first_working(at(), "keeping")
    done = at(workings=((10, "keeping"), (12, "releasing")))
    assert not first_working(done, "keeping") and first_working(done, "calling_back") and first_working(done, "forgetting")


def test_a_daylight_form_is_first_until_a_visit_it_performed_is_concluded() -> None:
    assert first_daylight(at(), WORLD, "bottle")
    assert not first_daylight(at(results=(("hob_bottle", "hob_dairy_made"),)), WORLD, "bottle")
    assert first_daylight(at(results=(("hob_bottle", "hob_dairy_made"),)), WORLD, "knot")
    assert first_daylight(at(results=(("hob_bottle", "left"),)), WORLD, "bottle")  # left unmade: not a performed form
    assert not first_daylight(at(results=(("wilf_smoke", "wilf_sickroom_bound"),)), WORLD, "smoke")


def test_a_one_tap_releasing_does_not_use_up_the_first_and_a_surface_one_does() -> None:
    one_tap = at(results=(("nan_undo_gran", "gran_freed"),))
    surfaced = at(results=(("abner_maud_sleep", "maud_sleeps"),))
    assert first_release(at(), WORLD) and first_release(one_tap, WORLD)
    assert not first_release(surfaced, WORLD)
