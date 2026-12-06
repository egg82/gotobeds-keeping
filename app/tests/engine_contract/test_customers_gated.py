"""A pool entry that waits (`engine/counter/customers.py`): `events` keeps an entry to the days a calendar event falls on,
and a `when` on a beat keeps it to the days after that beat's placed day, while the beat stands so. An entry that cannot
come is skipped and never spent, and the draw before the day it opens is the draw without it."""
from typing import Any

import pytest

from gotobeds_app.engine import Slot, World, after_day, calendar_from_data, coming, content_from_data

SEASONS: list[dict[str, Any]] = [{"id": "all", "when": {"each_year": [{"from": "01-01", "to": "12-31"}]}}]
EVENTS: list[dict[str, Any]] = [{"id": "carter", "name": "The carter", "when": {"weekdays": ["tuesday", "friday"]}}]
OPEN = {"ann": ("a1", "a2", "a3", "a4"), "bo": ("b1", "b2", "b3")}
CARTER = ("c1", "c2")
AFTER = ("d1", "d2")
SCENE_DAY = 5
DAYS = tuple(range(1, 41))
NOBODY: frozenset[int] = frozenset()


def _visit(villager: str, ident: str) -> dict[str, Any]:
    return {"id": ident, "villager": villager, "kind": "diagnosis", "source": "draft", "case": "case",
            "request": ["l"], "on_outcome": {"o": {"meets": "real_problem", "line": "l"}}}


def world() -> World:
    calendar = calendar_from_data({"first_day": "2026-01-01", "feasts": [], "events": EVENTS, "seasons": SEASONS,
                                   "moon": {"source": "none", "phases": []}})
    gated = [("cy", CARTER), ("di", AFTER)]
    pool = [{"visit": v, "source": "draft"} for vs in OPEN.values() for v in vs]
    pool += [{"visit": v, "source": "draft", "events": ["carter"]} for v in CARTER]
    pool += [{"visit": v, "source": "draft", "when": {"beat": "story", "is": ["seen"]}} for v in AFTER]
    content = content_from_data({
        "villagers": [{"id": v, "name": v, "role": "regular", "source": "draft"} for v in (*OPEN, "cy", "di")],
        "ingredients": [], "remedies": [], "recipes": [],
        "lines": [{"id": "l", "speaker": "shop", "mood": "neutral", "source": "draft", "text": "Words."}],
        "visits": [_visit(v, x) for v, xs in (*OPEN.items(), *gated) for x in xs],
        "scenes": [{"id": "story", "cast": [], "lines": ["l"], "source": "draft"}],
        "days": {"played": [{"day": d, "morning": ["story"] if d == SCENE_DAY else [], "afternoon": [], "night": [],
                             "customers": {"morning": 2}, "source": "draft"} for d in DAYS], "unplaced": []},
        "customers": {"pool": pool, "source": "draft"},
    })
    return World(calendar, content)


W = world()
SEEDS = range(1, 31)


def _came(seed: int, held: frozenset[int] | None, days: tuple[int, ...] = DAYS) -> dict[int, tuple[str, ...]]:
    return {d: coming(W, seed, d, Slot.MORNING, held) for d in days}


def test_an_entry_waiting_on_a_beat_opens_the_day_after_the_day_the_beat_is_placed() -> None:
    pool = W.content.customers
    assert pool is not None
    assert [after_day(W.content, c) for c in pool.pool if c.visit in AFTER] == [SCENE_DAY, SCENE_DAY]
    assert all(after_day(W.content, c) == 0 for c in pool.pool if c.visit not in AFTER)


@pytest.mark.parametrize("seed", SEEDS)
def test_an_entry_that_waits_never_changes_a_draw_before_the_day_it_opens(seed: int) -> None:
    early = tuple(d for d in DAYS if d <= SCENE_DAY)
    assert _came(seed, None, early) == _came(seed, NOBODY, early)


def test_an_entry_whose_beat_does_not_stand_never_comes_and_one_whose_beat_stands_comes_only_after_it() -> None:
    held = {s: _came(s, None) for s in SEEDS}
    unheld = {s: _came(s, NOBODY) for s in SEEDS}
    assert not {v for s in SEEDS for vs in unheld[s].values() for v in vs} & set(AFTER)
    came = {(s, d): v for s in SEEDS for d, vs in held[s].items() for v in vs if v in AFTER}
    assert came, "the probe can see an entry come"
    assert all(d > SCENE_DAY for _, d in came)


def test_an_entry_kept_to_an_event_comes_only_on_its_days_and_is_not_spent_on_the_days_it_cannot() -> None:
    carter = {d for d in DAYS if "carter" in {m.id for m in W.calendar.facts(d).events}}
    assert carter and carter != set(DAYS)
    seen: set[str] = set()
    for seed in SEEDS:
        for d, vs in _came(seed, None).items():
            for v in vs:
                if v in CARTER:
                    assert d in carter
                    seen.add(v)
    assert seen == set(CARTER), "each comes on some carter day, so none was spent on a day it could not come"
