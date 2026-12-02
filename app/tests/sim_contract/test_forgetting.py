"""The simulator over forgetting: the night's work check covers `Burn` (quiet when the listing comes true, red when its
hours, refusal or blanked labels do not), the players burn what is owed, and the case check plays each forgetting case
and its guided First."""
from dataclasses import replace

import pytest

from gotobeds_app.engine import Burn, ForgetWork, State, World, forget_work, new_game
from gotobeds_app.minigames.forget import Cut, Guide
from gotobeds_app.sim import check_cases
from gotobeds_app.sim.night import attempt_thread
from gotobeds_app.sim.players import threads
from tests.back_room_contract.test_forgetting import GUIDED, LOSES_THE_ICE, owed, world
from tests.minigames.forget.sample import first
from tests.sim_contract.lib import library


def test_the_check_is_quiet_when_the_listing_comes_true() -> None:
    w = world()
    assert attempt_thread(owed(w), Burn("v_pat", "door", None, None), w) == (None, [])
    after, found = attempt_thread(owed(w), Burn("v_pat", *GUIDED), w)
    assert after is not None and found == []
    assert attempt_thread(new_game(1, w), Burn("v_pat", *GUIDED), w) == (None, [])


@pytest.mark.parametrize("field", [{"hours": 1}, {"refused": "not_night"}, {"blanks": ("salve", "linctus", "tea")}])
def test_a_listing_that_does_not_come_true_goes_red(monkeypatch: pytest.MonkeyPatch, field: dict[str, object]) -> None:
    def shown(state: State, w: World) -> tuple[ForgetWork, ...]:
        return tuple(replace(x, **field) for x in forget_work(state, w))
    monkeypatch.setattr("gotobeds_app.sim.night.forget_work", shown)
    w = world()
    _, found = attempt_thread(owed(w, "real"), Burn("v_pat", *LOSES_THE_ICE), w)
    assert [v.invariant for v in found] == ["night_work_shown"]


def test_the_players_offer_a_burn_per_plan_winners_first() -> None:
    w = world()
    lib = replace(library(), forgettings={"first": first()})
    burns = threads(owed(w), lib, w, holding_only=True)
    assert burns and all(isinstance(b, Burn) for b in burns)
    assert Burn("v_pat", *GUIDED) in burns
    assert len(threads(owed(w), lib, w, holding_only=False)) == 27


def test_the_case_check_plays_each_forgetting_and_its_guide() -> None:
    lib = library()
    assert check_cases(replace(lib, forgettings={"first": first()})) == []
    case = first()
    assert case.guide is not None
    steps = (case.guide.steps[0], replace(case.guide.steps[1], act=Cut("door_wed")), case.guide.steps[2])
    bad = replace(case, guide=Guide(steps, case.guide.done))
    found = check_cases(replace(lib, forgettings={"first": bad}))
    assert [v.detail for v in found] == ["first fails guide_unforgotten", "first: the guided plan does not forget"]
