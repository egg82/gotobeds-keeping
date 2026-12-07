"""The night's work check goes red when the listing and the engine disagree, and stays quiet when they agree; so does the
check of the years a working's price says it leaves."""
from collections.abc import Callable
from dataclasses import replace

import pytest

from gotobeds_app.engine import (NightWork, Serve, State, Thread, World, apply, new_game, night_work, room_after_next,
                                 years_after_next)
from gotobeds_app.sim.night import attempt_thread, check_years_after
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


W = world()


def paid(k: int) -> State:
    return replace(new_game(1, W), workings=((1, "keeping"), (1, "forgetting")) * k)


def test_the_years_after_check_is_quiet_while_every_shown_figure_comes_true() -> None:
    assert all(check_years_after(paid(k), paid(k + 1), W) == [] for k in range(9))
    assert check_years_after(paid(3), paid(3), W) == []


def _room(shift: int) -> Callable[..., int | None]:
    def planted(s: State, w: World, more: int = 0) -> int | None:
        return None if (r := room_after_next(s, w, more)) is None else max(r + shift, 0)
    return planted


def _years_after_plus_one(s: State, w: World, more: int = 0) -> int:
    return years_after_next(s, w, more) + 1


@pytest.mark.parametrize(("name", "planted"), [
    ("years_after_next", _years_after_plus_one), ("room_after_next", _room(1)), ("room_after_next", _room(-1)),
])
def test_a_price_that_says_the_wrong_years_after_or_room_goes_red(monkeypatch: pytest.MonkeyPatch, name: str,
                                                                    planted: Callable[..., int | None]) -> None:
    monkeypatch.setattr(f"gotobeds_app.sim.night.{name}", planted)
    found = [v for k in range(9) for v in check_years_after(paid(k), paid(k + 1), W)]
    assert found and {v.invariant for v in found} == {"years_after_shown"}


def test_a_working_that_leaves_other_years_than_shown_goes_red(monkeypatch: pytest.MonkeyPatch) -> None:
    w = world()
    night = to_slot(renewing(w), w, 1, "night")
    monkeypatch.setattr("gotobeds_app.sim.night.years_after_next", _years_after_plus_one)
    _, found = attempt_thread(night, Thread("v_pat", RING), w)
    assert [v.invariant for v in found] == ["years_after_shown"]
