"""A villager's case family does not come again within the pool's `recur_gap` days, and when it comes back it opens on its
`again` line, never on its ask and signs again (`engine/counter/customers.py`, `engine/counter/news.py`, `sim/showings.py`)."""
from dataclasses import replace
from importlib import import_module

import pytest

from gotobeds_app.engine import Customers, World, new_game, request_lines
from gotobeds_app.engine.counter.customers import FRONT, coming, family, returning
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


def _back(seed: int) -> tuple[int, str]:
    return next((d, v) for d, v in _came(W, seed) if returning(W, seed, d, v))


def test_a_return_is_a_family_that_came_on_an_earlier_day_and_a_first_visit_is_not() -> None:
    came = _came(W, 1)
    first: dict[tuple[str, str], int] = {}
    for day, visit in came:
        key = family(W.content, visit)
        assert returning(W, 1, day, visit) == (key in first and first[key] < day)
        first.setdefault(key, day)
    assert any(returning(W, 1, d, v) for d, v in came) and not returning(W, 1, *came[0])


def test_a_return_says_its_again_line_then_only_the_rows_the_ask_and_signs_did_not_carry() -> None:
    day, visit = _back(1)
    v = W.content.visit_by_id[visit]
    state = replace(new_game(1, W), day=day, next_up=(visit,))
    assert v.again is not None and len(v.request) > 2
    assert request_lines(state, W, v)[:len(v.request) - 1] == (v.again, *v.request[2:])
    first = next(x for d, x in _came(W, 1) if not returning(W, 1, d, x))
    assert request_lines(replace(state, day=_day_of(1, first), next_up=(first,)), W, W.content.visit_by_id[first])[:2] == \
        W.content.visit_by_id[first].request[:2]


def _day_of(seed: int, visit: str) -> int:
    return next(d for d, v in _came(W, seed) if v == visit)


def _never(*_args: object, **_kw: object) -> bool:
    return False


def _shown(shows: Showings, seed: int, day: int, visit: str) -> list[str]:
    after = replace(new_game(seed, W), day=day, next_up=(visit,))
    return [x.detail for x in shows.record(after, W) if x.invariant == LINE_TWICE and " arrival " not in x.detail]


def test_the_simulator_passes_a_return_on_its_again_line_and_catches_one_that_repeats_the_ask(monkeypatch: pytest.MonkeyPatch) -> None:
    day, visit = _back(1)
    earlier = next(x for d, x in _came(W, 1) if d < day and family(W.content, x) == family(W.content, visit))
    shows = Showings()
    assert _shown(shows, 1, _day_of(1, earlier), earlier) == []
    assert _shown(shows, 1, day, visit) == []
    monkeypatch.setattr(import_module("gotobeds_app.engine.counter.news"), "returning", _never)
    shows = Showings()
    _shown(shows, 1, _day_of(1, earlier), earlier)
    bad = _shown(shows, 1, day, visit)
    ask = W.content.visit_by_id[visit].request[0]
    assert any(ask in d and "again, after" in d for d in bad) and any("without its return line" in d for d in bad)
