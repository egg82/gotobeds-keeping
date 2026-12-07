"""A villager's case family does not come again within the pool's `recur_gap` days, and when it comes back it opens on its
`again` line and then its `again_signs` line, never on its ask and signs again (`engine/counter/customers.py`, `engine/counter/news.py`, `sim/showings.py`)."""
from dataclasses import replace
from importlib import import_module

import pytest

from gotobeds_app.engine import Customers, State, World, new_game, request_lines
from gotobeds_app.engine.counter.customers import FRONT, coming, family
from gotobeds_app.engine.counter.news import with_news_said
from gotobeds_app.sim.showings import Showings
from gotobeds_app.sim.violation import LINE_TWICE
from tests.sim_contract.lib import library

W = library().world()
SEEDS = range(1, 7)


def _pool(world: World) -> Customers:
    assert world.content.customers is not None
    return world.content.customers


def _came(world: World, seed: int) -> list[tuple[int, str]]:
    return [(d.day, v) for d in world.content.days.played for slot in FRONT for v in coming(world, seed, d.day, slot)]


def _gaps(world: World, seed: int) -> list[int]:
    last: dict[tuple[str, str], int] = {}
    out: list[int] = []
    for day, visit in _came(world, seed):
        key = family(world.content, visit)
        if key in last:
            out.append(day - last[key])
        last[key] = day
    return out


def test_a_family_never_comes_again_inside_the_gap_and_the_control_without_it_does() -> None:
    gap = _pool(W).recur_gap
    assert gap == 28
    assert all(g >= gap for s in SEEDS for g in _gaps(W, s))
    pool = replace(_pool(W), recur_gap=None)
    loose = replace(W, content=replace(W.content, customers=pool))
    assert any(g < gap for s in SEEDS for g in _gaps(loose, s))


def test_the_gap_costs_no_customer() -> None:
    pool = replace(_pool(W), recur_gap=None)
    loose = replace(W, content=replace(W.content, customers=pool))
    assert all(len(_came(W, s)) == len(_came(loose, s)) for s in SEEDS)


def _pair(seed: int) -> tuple[int, str, str]:
    """(day, visit, earlier) for a visit drawn on a later day than another of its case family."""
    first: dict[tuple[str, str], str] = {}
    for day, visit in _came(W, seed):
        key = family(W.content, visit)
        if key in first and first[key] != visit:
            return day, visit, first[key]
        first.setdefault(key, visit)
    raise AssertionError("no family came back")


def _at(seed: int, day: int, visit: str, said: tuple[tuple[str, str, int], ...] = ()) -> State:
    """The save as `visit` arrives at the counter on `day`: the arrival writes its family into `said`, as play does."""
    return with_news_said(replace(new_game(seed, W), day=day, next_up=(visit,), said=said), W)


def _earlier(seed: int, day: int, visit: str) -> tuple[tuple[str, str, int], ...]:
    """What the save has said once `visit` has come to the counter on `day`."""
    return _at(seed, day, visit).said


def _says(state: State, visit: str) -> tuple[str, ...]:
    return request_lines(state, W, W.content.visit_by_id[visit])


def _skipped_day_gets_the_plain_ask() -> None:
    day, visit, earlier = _pair(1)
    v = W.content.visit_by_id[visit]
    assert v.again is not None and v.again_signs is not None and len(v.request) > 2
    came = _at(1, day, visit, _earlier(1, _day_of(1, earlier), earlier))
    assert _says(came, visit)[:len(v.request)] == (v.again, v.again_signs, *v.request[2:])
    assert _says(_at(1, day, visit), visit)[:2] == v.request[:2]


def _day_of(seed: int, visit: str) -> int:
    return next(d for d, v in _came(W, seed) if v == visit)


def test_a_return_says_its_again_line_once_the_family_has_been_at_the_counter_and_a_skipped_day_does_not_count() -> None:
    _skipped_day_gets_the_plain_ask()


def test_keying_the_return_on_the_draw_instead_of_the_save_fails_the_skipped_day_case(monkeypatch: pytest.MonkeyPatch) -> None:
    def drawn(state: State, world: World, visit: str) -> bool:
        return any(family(world.content, v) == family(world.content, visit) and d < state.day for d, v in _came(world, state.seed))

    monkeypatch.setattr(import_module("gotobeds_app.engine.counter.news"), "has_come", drawn)
    with pytest.raises(AssertionError):
        _skipped_day_gets_the_plain_ask()


def _never(*_args: object) -> bool:
    return False


def _shown(shows: Showings, state: State) -> list[str]:
    return [x.detail for x in shows.record(state, W) if x.invariant == LINE_TWICE and " arrival " not in x.detail]


def test_the_simulator_passes_a_return_on_its_again_line_and_catches_one_that_repeats_the_ask(monkeypatch: pytest.MonkeyPatch) -> None:
    day, visit, earlier = _pair(1)
    said = _earlier(1, _day_of(1, earlier), earlier)
    shows = Showings()
    assert _shown(shows, _at(1, _day_of(1, earlier), earlier)) == []
    assert _shown(shows, _at(1, day, visit, said)) == []
    monkeypatch.setattr(import_module("gotobeds_app.engine.counter.news"), "has_come", _never)
    shows = Showings()
    _shown(shows, _at(1, _day_of(1, earlier), earlier))
    bad = _shown(shows, _at(1, day, visit, said))
    ask = W.content.visit_by_id[visit].request[0]
    assert any(ask in d and "again, after" in d for d in bad) and any("without its return line" in d for d in bad)
