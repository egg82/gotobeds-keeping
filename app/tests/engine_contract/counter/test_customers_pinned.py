"""A pinned pool entry (`engine/counter/customers.py`): it takes its day's first morning seat with the day's count
unchanged, its villager comes in no other slot of that day, and it is drawn on no other day in its pinned season (cold),
though it may come as an ordinary visit in another (warm). The pin day's slots seat exactly the written count, or as
many as the villagers left once the pinned one is out: the small pool runs its afternoon short on some seeds, a full
pool never."""
from typing import Any

import pytest

from gotobeds_app.engine import Slot, World, calendar_from_data, coming, content_from_data
from tests.engine_contract.test_customers import DAYS, PROBLEMS, SEASONS, WHO, day_row, visit_row

PIN_DAY, PINNED = 3, "b2"
WARM_FROM = 200


def world(pins: dict[str, int], problems: dict[str, tuple[str, ...]] = PROBLEMS) -> World:
    calendar = calendar_from_data({"first_day": "2026-01-01", "feasts": [], "events": [], "seasons": SEASONS,
                                   "moon": {"source": "none", "phases": []}})
    pool: list[dict[str, Any]] = [{"visit": v, "source": "draft", **({"day": pins[v]} if v in pins else {})}
                                  for vs in problems.values() for v in vs]
    content = content_from_data({
        "villagers": [{"id": v, "name": v, "role": "regular", "source": "draft"} for v in problems],
        "ingredients": [], "remedies": [], "recipes": [],
        "lines": [{"id": "l", "speaker": "shop", "mood": "neutral", "source": "draft", "text": "Words."}],
        "visits": [visit_row(v, x) for v, xs in problems.items() for x in xs],
        "scenes": [{"id": "story", "cast": ["bo"], "lines": ["l"], "source": "draft"}],
        "days": {"played": [day_row(d) for d in DAYS], "unplaced": []},
        "customers": {"pool": pool, "source": "draft"},
    })
    return World(calendar, content)


FREE, PINNED_W = world({}), world({PINNED: PIN_DAY})
FULL = {**PROBLEMS, "ed": ("e1", "e2"), "fy": ("f1", "f2"), "gu": ("g1",)}
FULL_W = world({PINNED: PIN_DAY}, FULL)
SLOTS = (Slot.MORNING, Slot.AFTERNOON)


@pytest.mark.parametrize("seed", range(12))
def test_a_pinned_visit_takes_its_days_first_morning_seat_and_comes_on_no_other_day_of_its_season(seed: int) -> None:
    for d in DAYS:
        for slot in SLOTS:
            got, free = coming(PINNED_W, seed, d, slot), coming(FREE, seed, d, slot)
            want = seats(PINNED_W, PROBLEMS, seed, slot) if d == PIN_DAY else len(free)
            assert len(got) == want or d > PIN_DAY, "the day's count is unchanged but for villagers run short"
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


def test_a_pinned_visit_comes_as_an_ordinary_one_in_another_season() -> None:
    warm = [d for d in DAYS if d >= WARM_FROM]
    came = sum(any(PINNED in coming(PINNED_W, seed, d, s) for d in warm for s in SLOTS) for seed in range(40))
    assert came > 10, "the warm bag holds the pin like any other visit"


def seats(w: World, problems: dict[str, tuple[str, ...]], seed: int, slot: Slot) -> int:
    """How many the pin day's `slot` seats: the written count, or fewer when the villagers with visits left, once the
    pinned one is left out, run short; the morning's pin takes its seat first."""
    before = [(d, s) for d in DAYS if d < PIN_DAY for s in SLOTS] + [(PIN_DAY, Slot.MORNING)] * (slot is Slot.AFTERNOON)
    used = {x for d, s in before for x in coming(w, seed, d, s)} | {PINNED}
    left = len([v for v, xs in problems.items() if v != WHO[PINNED] and set(xs) - used])
    written = day_row(PIN_DAY)["customers"][slot.value]
    return 1 + min(written - 1, left) if slot is Slot.MORNING else min(written, left)


def test_the_pin_days_slots_seat_exactly_as_many_as_villagers_left_once_the_pinned_one_is_out() -> None:
    short = 0
    for seed in range(40):
        for slot in SLOTS:
            assert len(coming(PINNED_W, seed, PIN_DAY, slot)) == seats(PINNED_W, PROBLEMS, seed, slot)
        short += len(coming(PINNED_W, seed, PIN_DAY, Slot.AFTERNOON)) < day_row(PIN_DAY)["customers"]["afternoon"]
    assert short > 0, "the thin pool runs the pin day's afternoon one short on some seeds"


def test_a_full_pool_seats_the_written_count_on_the_pin_day() -> None:
    for seed in range(40):
        for slot in SLOTS:
            got = coming(FULL_W, seed, PIN_DAY, slot)
            assert len(got) == seats(FULL_W, FULL, seed, slot) == day_row(PIN_DAY)["customers"][slot.value]
