"""Who of the front room's ordinary customers comes (`engine/counter/customers.py`): as many as the played day writes, after
its placed beats, drawn by the seed through two shuffle bags a season, nobody twice in a slot, nobody the day's own beats
bring, and no villager's problem again in a season. The calendar runs from 1 January
with a cold half and a warm half."""
from collections import Counter
from typing import Any

import pytest

from gotobeds_app.engine import Slot, State, World, calendar_from_data, coming, content_from_data, slot_beats
from gotobeds_app.engine.chance import draw, nth

SEASONS: list[dict[str, Any]] = [{"id": "cold", "when": {"each_year": [{"from": "01-01", "to": "06-30"}]}},
                                 {"id": "warm", "when": {"each_year": [{"from": "07-01", "to": "12-31"}]}}]
PROBLEMS = {"ann": ("a1", "a2", "a3"), "bo": ("b1", "b2"), "cy": ("c1",), "di": ("d1", "d2")}
COLD_ONLY = "a3"
DAYS = (1, 2, 3, 4, 5, 6, 200, 201)


def visit_row(villager: str, ident: str) -> dict[str, Any]:
    return {"id": ident, "villager": villager, "kind": "diagnosis", "source": "draft", "case": "case",
            "request": ["l"], "on_outcome": {"o": {"meets": "real_problem", "line": "l"}}}


def day_row(day: int) -> dict[str, Any]:
    out: dict[str, Any] = {"day": day, "morning": ["story"] if day == 2 else [], "afternoon": [], "night": [], "source": "draft"}
    out["customers"] = {"morning": 1} if day == 1 else {"morning": 3, "afternoon": 1}
    return out


def world() -> World:
    calendar = calendar_from_data({"first_day": "2026-01-01", "feasts": [], "events": [], "seasons": SEASONS,
                                   "moon": {"source": "none", "phases": []}})
    pool = [{"visit": v, "source": "draft", **({"seasons": ["cold"]} if v == COLD_ONLY else {})} for vs in PROBLEMS.values() for v in vs]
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


W = world()
WHO = {x: v for v, xs in PROBLEMS.items() for x in xs}


def test_the_written_count_comes_after_the_placed_beats_and_none_at_night() -> None:
    at = State(seed=5, day=2, slot=Slot.MORNING, hours_left=4, turn=0)
    beats = slot_beats(at, W, 2, Slot.MORNING)
    assert beats[0] == "story" and len(beats) == 4 and all(b in WHO for b in beats[1:])
    assert len(coming(W, 5, 1, Slot.MORNING)) == 1 and len(coming(W, 5, 3, Slot.AFTERNOON)) == 1
    assert coming(W, 5, 3, Slot.NIGHT) == () and coming(W, 5, 7, Slot.MORNING) == (), "nobody at night or on a day not played"


def test_the_seed_decides_who_comes_and_the_same_seed_always_brings_the_same() -> None:
    def run(seed: int) -> tuple[tuple[str, ...], ...]:
        return tuple(coming(W, seed, d, s) for d in DAYS for s in (Slot.MORNING, Slot.AFTERNOON))
    assert all(run(s) == run(s) for s in range(5))
    assert run(3) == tuple(coming(world(), 3, d, s) for d in DAYS for s in (Slot.MORNING, Slot.AFTERNOON)), "worked out afresh"
    assert len({run(s) for s in range(20)}) > 10


@pytest.mark.parametrize("seed", range(12))
def test_nobody_comes_twice_in_a_slot_nor_on_a_day_their_own_beat_is_placed(seed: int) -> None:
    for d in DAYS:
        for slot in (Slot.MORNING, Slot.AFTERNOON):
            who = [WHO[v] for v in coming(W, seed, d, slot)]
            assert len(who) == len(set(who)) <= day_row(d)["customers"].get(slot.value, 0)
            assert d != 2 or "bo" not in who, "Bo is in day 2's story beat"


@pytest.mark.parametrize("seed", range(12))
def test_a_villagers_problem_never_comes_again_before_their_bag_for_the_season_has_come_round(seed: int) -> None:
    cold = [v for d in DAYS if d < 182 for s in (Slot.MORNING, Slot.AFTERNOON) for v in coming(W, seed, d, s)]
    warm = [v for d in DAYS if d >= 182 for s in (Slot.MORNING, Slot.AFTERNOON) for v in coming(W, seed, d, s)]
    assert COLD_ONLY not in warm, "a cold-only problem keeps to the cold days"
    for came, season in ((cold, "cold"), (warm, "warm")):
        for villager, problems in PROBLEMS.items():
            bag = len([p for p in problems if season == "cold" or p != COLD_ONLY])
            theirs = [v for v in came if WHO[v] == villager]
            assert all(len(set(theirs[i:i + bag])) == len(theirs[i:i + bag]) for i in range(0, len(theirs), bag))
    assert Counter(WHO[v] for v in cold).keys() == set(PROBLEMS), "every villager the cold pool holds comes"


@pytest.mark.parametrize("seed", range(12))
def test_a_villager_whose_bag_is_spent_is_out_of_the_draw_until_the_season_turns(seed: int) -> None:
    for days in ([d for d in DAYS if d < 182], [d for d in DAYS if d >= 182]):
        came = [v for d in days for s in (Slot.MORNING, Slot.AFTERNOON) for v in coming(W, seed, d, s)]
        assert came and len(came) == len(set(came)), "no villager-and-problem pair twice in a season"
        assert sum(WHO[v] == "cy" for v in came) == 1, "cy has one problem, so comes once"


@pytest.mark.parametrize("seed", range(12))
def test_a_slot_has_the_written_count_unless_every_villager_left_is_in_it_or_away(seed: int) -> None:
    for season, days in (("cold", [d for d in DAYS if d < 182]), ("warm", [d for d in DAYS if d >= 182])):
        used = Counter[str]()
        bag = {v: len([p for p in ps if season == "cold" or p != COLD_ONLY]) for v, ps in PROBLEMS.items()}
        for d in days:
            for slot in (Slot.MORNING, Slot.AFTERNOON):
                got = {WHO[v] for v in coming(W, seed, d, slot)}
                want = day_row(d)["customers"].get(slot.value, 0)
                away = {"bo"} if d == 2 else set[str]()
                assert len(coming(W, seed, d, slot)) <= want, "never more than the day writes"
                used.update(got)
                if len(got) < want:
                    left = [v for v in bag if used[v] < bag[v]]
                    assert all(v in away | got for v in left), "an away villager never holds a slot: short only when everyone left is in it or away"


def test_nth_is_the_draw_a_kept_count_would_make() -> None:
    items = ("x", "y", "z", "w")
    state, drawn = State(seed=9, day=1, slot=Slot.MORNING, hours_left=4, turn=0), list[str]()
    for _ in range(10):
        item, state = draw(state, "s", items)
        drawn.append(item)
    assert drawn == [nth(9, "s", n, items) for n in range(10)]
    with pytest.raises(ValueError):
        nth(9, "s", 0, ())


def test_no_villager_comes_twice_while_another_with_visits_left_who_could_have_come_that_slot_has_not_come_once() -> None:
    """Day 2's story brings Bo, who is passed over that day, keeps their place and comes first once they can."""
    for seed in range(40):
        for season, days in (("cold", [d for d in DAYS if d < 182]), ("warm", [d for d in DAYS if d >= 182])):
            bag = {v: len([p for p in ps if season == "cold" or p != COLD_ONLY]) for v, ps in PROBLEMS.items()}
            came = Counter[str]()
            for d in days:
                for slot in (Slot.MORNING, Slot.AFTERNOON):
                    here = set[str]()
                    for who in (WHO[v] for v in coming(W, seed, d, slot)):
                        can = [u for u in bag if came[u] < bag[u] and u not in here and not (d == 2 and u == "bo")]
                        assert all(came[u] >= came[who] for u in can), f"seed {seed} {season} day {d}: {who} again before {can}"
                        came[who] += 1
                        here.add(who)


SEEN_POOL = {"ann": ("a1", "a2", "a3"), "bo": ("b1", "b2")}
WARM_ONLY = ("a3", "b2")
COLD_DAYS, WARM_DAYS = (1, 2), (200, 201, 202, 203, 204, 205)


def seen_world() -> World:
    """Two cold customers from a1, a2, b1; then one a day in the warm, whose pool adds a3 and b2."""
    calendar = calendar_from_data({"first_day": "2026-01-01", "feasts": [], "events": [], "seasons": SEASONS,
                                   "moon": {"source": "none", "phases": []}})
    content = content_from_data({
        "villagers": [{"id": v, "name": v, "role": "regular", "source": "draft"} for v in SEEN_POOL],
        "ingredients": [], "remedies": [], "recipes": [],
        "lines": [{"id": "l", "speaker": "shop", "mood": "neutral", "source": "draft", "text": "Words."}],
        "visits": [visit_row(v, x) for v, xs in SEEN_POOL.items() for x in xs], "scenes": [],
        "days": {"played": [{"day": d, "morning": [], "afternoon": [], "night": [], "source": "draft",
                             "customers": {"morning": 1}} for d in (*COLD_DAYS, *WARM_DAYS)], "unplaced": []},
        "customers": {"pool": [{"visit": x, "source": "draft", **({"seasons": ["warm"]} if x in WARM_ONLY else {})}
                               for xs in SEEN_POOL.values() for x in xs], "source": "draft"},
    })
    return World(calendar, content)


@pytest.mark.parametrize("seed", range(24))
def test_a_visit_seen_in_an_earlier_season_waits_until_the_seasons_unseen_ones_have_come(seed: int) -> None:
    w = seen_world()
    cold = [v for d in COLD_DAYS for v in coming(w, seed, d, Slot.MORNING)]
    warm = [coming(w, seed, d, Slot.MORNING) for d in WARM_DAYS]
    assert len(cold) == 2 and len(set(cold)) == 2
    fresh, again, after = [v for vs in warm[:3] for v in vs], [v for vs in warm[3:5] for v in vs], warm[5]
    assert len(fresh) == 3 and not set(fresh) & set(cold), "the warm's three unseen visits come before any seen one"
    assert sorted(again) == sorted(cold), "once the unseen ones have come, the seen ones come back"
    assert after == (), "and then the warm's bag is spent"
