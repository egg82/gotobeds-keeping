"""A releasing with one winning charm set plays in one tap (`ReleaseWork.one_tap`, read off the solver's `Check.sets`):
the listing says so, and `Unthread` with no charms takes that set off. A guided First, or a case whose winners take off
two different sets, plays its surface, and an empty plan there releases nothing. The world is `test_release.py`'s."""
from dataclasses import replace

from gotobeds_app.content.keeping import RingRelease
from gotobeds_app.engine import Serve, Unthread, World, apply, new_game, release_work
from tests.back_room_contract.test_release import HEM, owed, world
from tests.minigames.unthread.sample import first, two_sets
from tests.visits_contract.build import refusal, to_slot


def _with_maud(case: RingRelease) -> World:
    w = world()
    return replace(w, releases={**w.releases, "maud": case})


def test_one_winning_set_lists_one_tap_and_an_empty_plan_takes_that_set_off() -> None:
    w = world()
    night = owed(w, "real")
    [work] = release_work(night, w)
    assert (work.release, work.one_tap) == ("maud", True)
    after = apply(night, Unthread("v_pat", ()), w)
    assert after.results[-1] == ("v_pat", "wed_freed")
    assert (after.wall[0].off, after.wall[0].settled) == (HEM, ("wed",))


def test_the_guided_first_plays_its_surface_at_one_winning_set() -> None:
    w = world()
    night = owed(w)
    [work] = release_work(night, w)
    assert (work.release, work.one_tap) == ("first", False)
    assert first().guide is not None
    assert refusal(night, Unthread("v_pat", ()), w) == "unreleased"


def test_the_guided_first_without_its_guide_plays_in_one_tap() -> None:
    w = replace(world(), releases={**world().releases, "first": RingRelease("r", replace(first(), guide=None))})
    [work] = release_work(owed(w), w)
    assert work.one_tap


def test_two_winning_sets_play_the_surface() -> None:
    w = _with_maud(RingRelease("r", two_sets()))
    night = to_slot(apply(new_game(1, w), Serve("v_pat", "c1", "real"), w), w, 1, "night")
    [work] = release_work(night, w)
    assert not work.one_tap
    assert refusal(night, Unthread("v_pat", ()), w) == "unreleased"
