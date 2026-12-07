"""The simulator over releasing: the night's work check covers `Unthread` (quiet when the listing comes true, red when its
hours or slept-through morning do not), and the case check plays each releasing case and its guided First."""
from dataclasses import replace

import pytest

from gotobeds_app.content.deadline_checks import acting_slots
from gotobeds_app.content.unthreadings import Unthreading
from gotobeds_app.engine import Open, ReleaseWork, Serve, Slot, State, Unthread, Visit, World, apply, new_game, release_work
from gotobeds_app.minigames.ring.unthread import Guide, Take
from gotobeds_app.sim import check_cases
from gotobeds_app.sim.deadlines import check_deadlines
from gotobeds_app.sim.night import attempt_thread
from tests.back_room_contract.test_release import world
from tests.minigames.unthread.sample import first
from tests.sim_contract.lib import library
from tests.visits_contract.build import to_slot


def night(w: World) -> State:
    return to_slot(apply(new_game(1, w), Serve("v_pat", "c1", "renew"), w), w, 1, "night")


def test_the_check_is_quiet_when_the_listing_comes_true() -> None:
    w = world()
    assert attempt_thread(night(w), Unthread("v_pat", ("thread",)), w) == (None, [])
    after, found = attempt_thread(night(w), Unthread("v_pat", ("lead",)), w)
    assert after is not None and found == []
    assert attempt_thread(new_game(1, w), Unthread("v_pat", ("lead",)), w) == (None, [])


@pytest.mark.parametrize("field", [{"hours": 1}, {"sleeps": 9}, {"refused": "not_night"}])
def test_a_listing_that_does_not_come_true_goes_red(monkeypatch: pytest.MonkeyPatch, field: dict[str, object]) -> None:
    def shown(state: State, w: World) -> tuple[ReleaseWork, ...]:
        return tuple(replace(x, **field) for x in release_work(state, w))
    monkeypatch.setattr("gotobeds_app.sim.night.release_work", shown)
    w = world()
    _, found = attempt_thread(night(w), Unthread("v_pat", ("lead",)), w)
    assert [v.invariant for v in found] == ["night_work_shown"]


def test_the_case_check_plays_each_releasing_and_its_guide() -> None:
    lib = library()
    sound = replace(lib, unthreadings={"first": Unthreading("r", first())})
    assert check_cases(sound) == []
    case = first()
    assert case.guide is not None
    bad = replace(case, guide=Guide((replace(case.guide.steps[0], act=Take("thread")), case.guide.steps[1]), case.guide.done))
    found = check_cases(replace(lib, unthreadings={"first": Unthreading("r", bad)}))
    assert [v.detail for v in found] == ["first fails guide_unreleased", "first: the guided plan does not release"]


def test_a_releasing_is_worked_at_night_for_the_deadline_check() -> None:
    w = world()
    [pat] = [v for v in w.content.visits if v.id == "v_pat"]
    assert acting_slots(pat, w.content) == (Slot.NIGHT,)


def test_the_deadline_check_counts_a_slept_morning_as_shut(monkeypatch: pytest.MonkeyPatch) -> None:
    w = world()
    slept = apply(night(w), Unthread("v_pat", ("lead",)), w)
    def mornings_only(visit: Visit, content: object) -> tuple[Slot, ...]:
        return (Slot.MORNING,)
    monkeypatch.setattr("gotobeds_app.sim.deadlines.acting_slots", mornings_only)
    pinned = replace(slept, ledger=(Open("v_reg", 2),))
    found = check_deadlines(slept, pinned, w)
    assert [v.invariant for v in found] == ["deadline_closed"]
    awake = replace(slept, slept=())
    assert check_deadlines(awake, replace(awake, ledger=(Open("v_reg", 2),)), w) == []
