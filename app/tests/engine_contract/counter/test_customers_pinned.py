"""A pinned pool entry (`engine/counter/customers.py`): it takes its day's first morning seat with the day's count
unchanged, its villager comes in no other slot of that day, and it is drawn on no other day in its pinned season (cold),
though it may come as an ordinary visit in another (warm). The fixture's pool is small, so a later slot, the pin day's
afternoon among them, may run a customer short."""
from typing import Any

import pytest

from gotobeds_app.engine import Slot, World, calendar_from_data, coming, content_from_data
from tests.engine_contract.test_customers import DAYS, PROBLEMS, SEASONS, WHO, day_row, visit_row

PIN_DAY, PINNED = 3, "b2"
WARM_FROM = 200


def world(pins: dict[str, int]) -> World:
    calendar = calendar_from_data({"first_day": "2026-01-01", "feasts": [], "events": [], "seasons": SEASONS,
                                   "moon": {"source": "none", "phases": []}})
    pool: list[dict[str, Any]] = [{"visit": v, "source": "draft", **({"day": pins[v]} if v in pins else {})}
                                  for vs in PROBLEMS.values() for v in vs]
    content = content_from_data({
        "villagers": [{"id": v, "name": v, "role": "regular", "source": "draft"} for v in PROBLEMS],
        "ingredients": [], "remedies": [], "recipes": [],
        "lines": [{"id": "l", "speaker": "shop", "mood": "neutral", "source": "draft", "text": "Words."}],
        "visits": [visit_row(v, x) for v, xs in PROBLEMS.items() for x in xs],
        "scenes": [{"id": "story", "cast": ["bo"], "lines": ["l"], "source": "draft"}],
        "days": {"played": [day_row(d) for d in DAYS], "unplaced": []},
        "customers": {"pool": pool, "source": "draft"},
    })
    return World(calendar, content)


FREE, PINNED_W = world({}), world({PINNED: PIN_DAY})
SLOTS = (Slot.MORNING, Slot.AFTERNOON)


@pytest.mark.parametrize("seed", range(12))
def test_a_pinned_visit_takes_its_days_first_morning_seat_and_comes_on_no_other_day_of_its_season(seed: int) -> None:
    for d in DAYS:
        for slot in SLOTS:
            got, free = coming(PINNED_W, seed, d, slot), coming(FREE, seed, d, slot)
            assert len(got) == len(free) or d > PIN_DAY or (d, slot) == (PIN_DAY, Slot.AFTERNOON), "the day's count is unchanged"
            who = [WHO[v] for v in got]
            assert len(who) == len(set(who)), "nobody twice in a slot"
            if (d, slot) == (PIN_DAY, Slot.MORNING):
                assert got[0] == PINNED
            elif d < WARM_FROM:
                assert PINNED not in got


def test_a_pinned_villager_comes_no_second_time_on_its_pin_day() -> None:
    later = [coming(PINNED_W, seed, PIN_DAY, Slot.AFTERNOON) for seed in range(40)]
    assert sum(map(bool, later)) > 10, "the pin day's afternoon draws someone on many seeds"
    assert not [got for got in later if WHO[PINNED] in {WHO[v] for v in got}]


def test_draws_before_the_pinned_day_are_those_of_the_unpinned_pool_where_it_was_not_drawn() -> None:
    moved = 0
    for seed in range(40):
        early = [(d, s) for d in DAYS if d < PIN_DAY for s in SLOTS]
        if any(PINNED in coming(FREE, seed, d, s) for d, s in early):
            moved += 1
            continue
        assert all(coming(PINNED_W, seed, d, s) == coming(FREE, seed, d, s) for d, s in early)
    assert 0 < moved < 40, "both kinds of seed were seen"


@pytest.mark.xfail(strict=True, reason="#1079: a pin is spent and seen in every season")
def test_a_pinned_visit_comes_as_an_ordinary_one_in_another_season() -> None:
    warm = [d for d in DAYS if d >= WARM_FROM]
    came = sum(any(PINNED in coming(PINNED_W, seed, d, s) for d in warm for s in SLOTS) for seed in range(40))
    assert came > 10, "the warm bag holds the pin like any other visit"
