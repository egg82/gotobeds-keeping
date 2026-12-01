"""The simulator over calling back: the night's work check covers `CallBack` (quiet when the listing comes true, red when
its hours or years do not), the case check plays each calling case and its guide, a diligent player calls back what it
owes, and a calling owed with its sundew out of reach is a failure (design ruling on #99)."""
import random
from dataclasses import replace

import pytest

from gotobeds_app.content.callings import BottleCalling
from gotobeds_app.engine import CallBack, CallWork, Serve, State, World, apply, call_work, content_from_data, new_game
from gotobeds_app.minigames.bottle import Add, Guide
from gotobeds_app.sim import check_cases
from gotobeds_app.sim.deadlines import check_calling_stock
from gotobeds_app.sim.night import attempt_thread
from gotobeds_app.sim.players import diligent_player
from tests.back_room_contract.test_call import BAND, call_content, world
from tests.minigames.bottle.sample import first, lettice
from tests.sim_contract.lib import library
from tests.visits_contract.build import to_slot


def night(w: World, remedy: str = "renew") -> State:
    return to_slot(apply(new_game(1, w), Serve("v_pat", "c1", remedy), w), w, 1, "night")


def test_the_check_is_quiet_when_the_listing_comes_true() -> None:
    w = world()
    assert attempt_thread(night(w), CallBack("v_pat", ("honey", "water")), w) == (None, [])
    after, found = attempt_thread(night(w), CallBack("v_pat", BAND), w)
    assert after is not None and found == []
    assert attempt_thread(new_game(1, w), CallBack("v_pat", BAND), w) == (None, [])


@pytest.mark.parametrize("field", [{"hours": 1}, {"years": 9}, {"refused": "not_night"}])
def test_a_listing_that_does_not_come_true_goes_red(monkeypatch: pytest.MonkeyPatch, field: dict[str, object]) -> None:
    def shown(state: State, w: World) -> tuple[CallWork, ...]:
        return tuple(replace(x, **field) for x in call_work(state, w))
    monkeypatch.setattr("gotobeds_app.sim.night.call_work", shown)
    w = world()
    _, found = attempt_thread(night(w), CallBack("v_pat", BAND), w)
    assert [v.invariant for v in found] == ["night_work_shown"]


def test_the_case_check_plays_each_calling_and_its_guide() -> None:
    lib = library()
    sound = replace(lib, callings={"first": BottleCalling("r", first()), "lettice": BottleCalling("j", lettice())})
    assert check_cases(sound) == []
    case = first()
    assert case.guide is not None
    swapped = Guide((replace(case.guide.steps[0], act=Add("honey")), replace(case.guide.steps[1], act=Add("water")),
                     case.guide.steps[2]), case.guide.walk)
    found = check_cases(replace(lib, callings={"first": BottleCalling("r", replace(case, guide=swapped))}))
    assert [v.detail for v in found] == ["first fails guide_uncalled", "first: the guided bottle does not call"]


def test_a_diligent_player_seals_the_bottle_it_owes() -> None:
    w = world()
    lib = replace(library(), callings={"first": BottleCalling("band", first())})
    command = diligent_player(night(w), lib, w, random.Random(1))
    assert command == CallBack("v_pat", BAND)


def test_a_calling_owed_with_its_sundew_out_of_reach_fails() -> None:
    w = world()
    before = to_slot(new_game(1, w), w, 1, "morning")
    after = apply(before, Serve("v_pat", "c1", "real"), w)
    assert [v.invariant for v in check_calling_stock(before, after, w)] == ["calling_stock"]
    held = replace(after, stock=(("sundew", 1),))
    assert check_calling_stock(before, held, w) == []
    assert check_calling_stock(before, apply(before, Serve("v_pat", "c1", "renew"), w), w) == []


def _foraged(arrives: int) -> World:
    data = call_content()
    data["sourcing"] = [{"id": "ask_pat", "name": "Ask Pat", "from": {"kind": "forage", "villager": "pat"}, "hours": 1,
                         "arrives_in_days": arrives, "brings": {"sundew": 1}, "source": "draft"}]
    return replace(world(), content=content_from_data(data))


def test_a_forager_placed_in_time_puts_the_sundew_in_reach() -> None:
    w = _foraged(1)
    before = new_game(1, w)
    assert check_calling_stock(before, apply(before, Serve("v_pat", "c1", "real"), w), w) == []
    w = _foraged(5)
    after = apply(before, Serve("v_pat", "c1", "real"), w)
    assert [v.invariant for v in check_calling_stock(before, after, w)] == ["calling_stock"]
