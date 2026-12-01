"""The night's work check goes red when the listing and the engine disagree, and stays quiet when they agree."""
from dataclasses import replace

import pytest

from gotobeds_app.engine import NightWork, Serve, State, Thread, World, apply, new_game, night_work
from gotobeds_app.sim.night import attempt_thread
from tests.back_room_contract.build import world
from tests.visits_contract.build import to_slot

RING = ("a", "b", "c")


def renewing(w: World) -> State:
    return apply(new_game(1, w), Serve("v_pat", "c1", "renew"), w)


def plant(monkeypatch: pytest.MonkeyPatch, years: int | None = None, hours: int | None = None,
          refused: str | None = "unchanged") -> None:
    """The sim sees a listing changed as given; the engine is untouched."""
    def shown(state: State, w: World) -> tuple[NightWork, ...]:
        out = night_work(state, w)
        out = tuple(replace(x, years=x.years if years is None else years, hours=x.hours if hours is None else hours)
                    for x in out)
        return out if refused == "unchanged" else tuple(replace(x, refused=refused) for x in out)
    monkeypatch.setattr("gotobeds_app.sim.night.night_work", shown)


def test_the_check_is_quiet_when_the_listing_comes_true() -> None:
    w = world()
    night = to_slot(renewing(w), w, 1, "night")
    assert attempt_thread(night, Thread("v_pat", ("c", "b", "a")), w) == (None, [])
    after, found = attempt_thread(night, Thread("v_pat", RING), w)
    assert after is not None and found == []
    assert attempt_thread(renewing(w), Thread("v_pat", RING), w) == (None, [])
    assert attempt_thread(new_game(1, w), Thread("v_pat", RING), w) == (None, [])


@pytest.mark.parametrize(("years", "hours"), [(99, None), (None, 1)])
def test_a_listing_whose_price_does_not_come_true_goes_red(monkeypatch: pytest.MonkeyPatch, years: int | None,
                                                           hours: int | None) -> None:
    w = world()
    night = to_slot(renewing(w), w, 1, "night")
    plant(monkeypatch, years=years, hours=hours)
    _, found = attempt_thread(night, Thread("v_pat", RING), w)
    assert [v.invariant for v in found] == ["night_work_shown"]


def test_a_listing_that_shows_the_work_open_when_it_is_not_goes_red(monkeypatch: pytest.MonkeyPatch) -> None:
    w = world()
    plant(monkeypatch, refused=None)
    _, found = attempt_thread(renewing(w), Thread("v_pat", RING), w)
    assert [v.invariant for v in found] == ["night_work_shown"]


def test_a_listing_that_shows_the_work_refused_when_it_is_open_goes_red(monkeypatch: pytest.MonkeyPatch) -> None:
    w = world()
    night = to_slot(renewing(w), w, 1, "night")
    plant(monkeypatch, refused="not_night")
    after, found = attempt_thread(night, Thread("v_pat", RING), w)
    assert after is not None and [v.invariant for v in found] == ["night_work_shown"]
