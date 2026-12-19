"""The front room's ordinary customers as shipped (#344): one on day one, after Bryony and making's First, one on day two,
after Josiah's cart, written per played day and none in an afternoon; each brings a reading from one of four shared
families, of two features in winter and thaw, three in green and four in harvest (#520); from day 4 every played morning before the ending brings three, keeping or not, or as many as the
day's own beats leave free, and one on an anchor day with no beat of its own, or only an echo pair or a visit that settles. Letting one go is free and leaves no record at all;
serving one takes an hour and records its outcome: no ledger, no trust, no stock, and no promise kept for the shop's
colouring."""
from dataclasses import replace

import pytest

from gotobeds_app.engine.content import Content
from gotobeds_app.engine import (SERVE_HOURS, Make, Next, Refused, Serve, Slot, Visit, Wait, apply, counter, is_customer,
                                 new_game, replay, slot_beats)
from gotobeds_app.engine.counter.draw_away import theirs
from gotobeds_app.engine.standing.record import record
from gotobeds_app.minigames.diagnosis import winners
from gotobeds_app.services import shipped

LIB = shipped()
WORLD = LIB.world()
POOL = LIB.content.customers
COBB_ALONE = {25}
EASTER_EVE = {61}
"""Day 61 brings two, so that Ivy, one of the ordinary customers, can be drawn in the days her Easter line is said (design ruling on #828)."""
"""The Thursday Cobb's call comes in the afternoon with nothing else on it: its morning brings one customer, as an anchor day's."""
DAY_ONE = (Serve("bryony_gran_tired", "bryony_sleepless", "sleep_tea"), Make("sleep_tea", "bryony_gran_tired"), Next())
"""Bryony served, her tea made for her (making's First), Ebba's label read."""


def echo_only_days(content: Content) -> set[int]:
    """The played days whose placed beats are all scenes marked `echo` or visits that `settle` (a standing arrangement
    is no beat of the day's own), a day with no beat at all among them."""
    echoes = {s.id for s in content.scenes if s.echo} | {v.id for v in content.visits if v.settles}
    return {d.day for d in content.days.played if all(b in echoes for beats in d.beats.values() for b in beats)}


def test_a_day_is_an_anchor_day_by_its_scenes_echo_field_not_by_their_ids() -> None:
    content = LIB.content
    day = next(d for d in content.days.played if d.day in echo_only_days(content) and any(bs for bs in d.beats.values()))
    first = next(b for bs in day.beats.values() for b in bs)
    unmarked = replace(content, scenes=tuple(replace(s, echo=False) if s.id == first else s for s in content.scenes))
    assert day.day not in echo_only_days(unmarked), "an echo scene unmarked ends the anchor day"
    scenes = content.scene_by_id
    placed = next(d for d in content.days.played if d.day not in echo_only_days(content) and
                  all(b in scenes for bs in d.beats.values() for b in bs))
    ids = {b for bs in placed.beats.values() for b in bs}
    marked = replace(content, scenes=tuple(replace(s, echo=True) if s.id in ids else s for s in content.scenes))
    assert echo_only_days(content) < echo_only_days(marked), "a scene with any id, marked echo, counts as one"


def test_a_settling_visit_leaves_an_anchor_day_one_by_its_settles_field() -> None:
    content = LIB.content
    day = next(d for d in content.days.played if d.day in echo_only_days(content) and
               any(content.visit_by_id[b].settles for bs in d.beats.values() for b in bs if b in content.visit_by_id))
    assert dict(day.customers) == {Slot.MORNING: 1}
    settling = {b for bs in day.beats.values() for b in bs if b in content.visit_by_id}
    unmarked = replace(content, visits=tuple(replace(v, settles=False) if v.id in settling else v for v in content.visits))
    assert day.day not in echo_only_days(unmarked), "a trade visit that does not settle is a beat of the day's own"


def test_every_morning_from_day_four_to_the_ending_brings_three_or_every_villager_left_free_but_the_walk_home_and_anchor_days() -> None:
    assert POOL is not None and LIB.content.endings is not None
    written = {d.day: dict(d.customers) for d in LIB.content.days.played}
    assert written[1] == written[2] == {Slot.MORNING: 1}
    quiet = {d.day for d in LIB.content.days.played if d.quiet}
    anchor = {d for d in echo_only_days(LIB.content) if d < LIB.content.endings.day} | COBB_ALONE
    assert anchor - COBB_ALONE, "the control: the shipped days hold anchor days with no beat"
    for day, counts in written.items():
        if day == 7:
            assert counts == {}, "the walk to the third post comes home before the counter opens (#456)"
        elif day in quiet:
            assert counts == {Slot.MORNING: 2}, "a quiet day keeps to its own scene and two customers (#632)"
        elif day in EASTER_EVE:
            assert counts == {Slot.MORNING: 2}, "the one anchor day in Ivy's Easter window with room for her brings two"
        elif day in anchor:
            assert counts == {Slot.MORNING: 1}, "an anchor day with no beat of its own, or only an echo pair, brings one customer"
        elif 4 <= day < LIB.content.endings.day:
            season = WORLD.calendar.facts(day).season
            marks = {m.id for m in WORLD.calendar.facts(day).events}
            open_to_all = [c for c in POOL.of(season) if c.when is None and (c.events is None or marks & set(c.events))]
            free = {WORLD.content.visit_by_id[c.visit].villager for c in open_to_all} - theirs(LIB.content, day)
            assert counts == {Slot.MORNING: min(3, len(free))}, day
    assert all(Slot.AFTERNOON not in c for c in written.values())


def test_a_keeping_done_changes_nobody_who_comes() -> None:
    day = replace(new_game(1, WORLD), day=46)
    kept = replace(day, workings=((10, "keeping"),))
    assert [b for b in slot_beats(day, WORLD, 46, Slot.MORNING) if is_customer(WORLD, b)] == \
        [b for b in slot_beats(kept, WORLD, 46, Slot.MORNING) if is_customer(WORLD, b)]


def test_a_customer_served_right_is_a_right_serve_on_the_counters_record() -> None:
    state = new_game(1, WORLD)
    for command in DAY_ONE:
        state = apply(state, command, WORLD)
    visit = WORLD.content.visit_by_id[counter(state, WORLD) or ""]
    answer = winners(LIB.cases[visit.case or ""])[0]
    served = apply(state, Serve(visit.id, answer.condition, answer.remedy), WORLD)
    before, after = record(state, WORLD), record(served, WORLD)
    assert (after.serves, after.right, after.broken) == (before.serves + 1, before.right + 1, before.broken)
    assert len(served.results) == len(state.results) + 1


@pytest.mark.parametrize("seed", [1, 2, 3, 4])
def test_day_one_brings_one_customer_after_bryony_and_the_label_and_day_two_one_after_the_cart(seed: int) -> None:
    state = new_game(seed, WORLD)
    one = [b for b in slot_beats(state, WORLD, 1, Slot.MORNING) if is_customer(WORLD, b)]
    assert slot_beats(state, WORLD, 1, Slot.MORNING)[:3] == ("bryony_gran_tired", "sleep_tea_label", *one) and len(one) == 1
    two = slot_beats(replace(state, day=2), WORLD, 2, Slot.MORNING)
    assert two[0] == "josiah_cart" and is_customer(WORLD, two[1]) and not is_customer(WORLD, two[2]), \
        "one on day 2, so the salt eels and the customer both fit the morning's hours"
    for command in DAY_ONE:
        state = apply(state, command, WORLD)
    assert counter(state, WORLD) == one[0], "the first unguided practice comes once the guided First is done"


def test_letting_a_customer_go_records_only_left_and_serving_one_records_only_its_outcome() -> None:
    """A customer turned away records `"left"` (docs/decisions/counter.md, "An ordinary customer let down is echoed")."""
    state = new_game(1, WORLD)
    for command in DAY_ONE:
        state = apply(state, command, WORLD)
    visit = WORLD.content.visit_by_id[counter(state, WORLD) or ""]
    gone = apply(state, Next(), WORLD)
    assert gone.results == (*state.results, (visit.id, "left")) and gone.let_down == ((visit.id, "left", state.day),)
    assert (gone.ledger, gone.stock, gone.trust) == (state.ledger, state.stock, state.trust)
    assert counter(gone, WORLD) != visit.id
    answer = winners(LIB.cases[visit.case or ""])[0]
    served = apply(state, Serve(visit.id, answer.condition, answer.remedy), WORLD)
    reply = visit.on_outcome[served.results[-1][1]]
    assert served.results[:-1] == state.results and reply.meets == "real_problem"
    assert (served.ledger, served.stock, served.trust) == (state.ledger, state.stock, state.trust)
    assert (gone.hours_left, served.hours_left) == (state.hours_left, state.hours_left - SERVE_HOURS) == (2, 1), \
        "letting them go is free; serving takes the hour the remedy is made up in"
    drained = apply(state, Wait(state.hours_left), WORLD)
    with pytest.raises(Refused, match="not_enough_hours"):
        apply(drained, Serve(visit.id, answer.condition, answer.remedy), WORLD)
    assert counter(apply(drained, Next(), WORLD), WORLD) != visit.id, "with no hours left they can still be let go"
    log = [*DAY_ONE, Serve(visit.id, answer.condition, answer.remedy)]
    assert replay(1, log, WORLD) == served


GROWN = {"winter": (2, 3), "thaw": (2, 3), "green": (3, 3), "harvest": (4, 4)}
"""Features and conditions of every reading in each season's bag (#520): days 1 and 2 draw from winter."""


def _family(visit: Visit) -> tuple[str, ...]:
    """The two features a reading's family starts from; a grown reading adds its own after them."""
    return tuple(f.id for f in LIB.cases[visit.case or ""].features[:2])


@pytest.mark.parametrize("season", GROWN)
def test_each_seasons_bag_holds_readings_of_its_size(season: str) -> None:
    assert POOL is not None
    cases = [LIB.cases[WORLD.content.visit_by_id[c.visit].case or ""] for c in POOL.of(season)]
    assert cases and {(len(c.features), len(c.conditions)) for c in cases} == {GROWN[season]}


def test_the_pool_draws_from_four_families_the_villagers_share() -> None:
    assert POOL is not None
    cases = {WORLD.content.visit_by_id[c.visit].case for c in POOL.pool}
    families = {_family(WORLD.content.visit_by_id[c.visit]) for c in POOL.pool}
    assert len(families) == 8 < len(cases), "four families are met in several readings each; four more are thaw or harvest readings of their own"
    by_case = {c: {WORLD.content.visit_by_id[x.visit].villager for x in POOL.pool if WORLD.content.visit_by_id[x.visit].case == c}
               for c in cases}
    assert any(len(v) > 1 for v in by_case.values()), "a reading comes from more than one villager"


def _asks_right(visit: Visit) -> bool:
    """The remedy `visit` asks for is the right one: no reply of it only meets the request."""
    return all(r.meets != "request" for r in visit.on_outcome.values())


def _spread(visits: list[Visit]) -> list[str]:
    """What keeps "never give what's asked" from being a rule the player can learn: between a quarter and two fifths of
    the visits ask for the right remedy, among them every family and every villager the visits come from."""
    right = [v for v in visits if _asks_right(v)]
    family = {v.id: _family(v) for v in visits}
    out = [] if 0.25 <= len(right) / len(visits) <= 0.40 else [f"{len(right)} of {len(visits)} ask right"]
    out += [f"no family {f} asks right" for f in sorted(set(family.values()) - {family[v.id] for v in right})]
    return out + [f"{w} never asks right" for w in sorted({v.villager for v in visits} - {v.villager for v in right})]


@pytest.mark.parametrize("season", GROWN)
def test_about_a_third_of_each_seasons_bag_asks_for_the_right_remedy_across_every_family_and_villager(season: str) -> None:
    assert POOL is not None
    visits = [WORLD.content.visit_by_id[c.visit] for c in POOL.of(season)]
    assert _spread(visits) == []
    assert _spread([v for v in visits if not _asks_right(v)])[0].startswith("0 of "), "a pool where none ask right is red"


def test_an_ask_for_the_right_remedy_points_at_the_condition_that_remedy_treats() -> None:
    assert POOL is not None
    lines = {x.id: x for x in WORLD.content.lines}
    for visit in (WORLD.content.visit_by_id[c.visit] for c in POOL.pool):
        case = LIB.cases[visit.case or ""]
        asked = next(p.id for s in lines[visit.request[0]].spans for p in s.points_at if p.kind == "condition")
        meets = {o: r.meets for o, r in visit.on_outcome.items()}
        named = [meets[case.remedy(r).outcome] for r in case.treats[asked]]
        assert named == ["real_problem" if _asks_right(visit) else "request"], visit.id
