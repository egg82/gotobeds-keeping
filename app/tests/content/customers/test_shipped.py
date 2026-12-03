"""The front room's ordinary customers as shipped (#344): one on day one, after Bryony and making's First, one on day two,
after Josiah's cart, written per played day and none in an afternoon; each brings a two-feature reading from one of four
shared families; three come each morning from day 4 until the keeping is usually first done, and later mornings rise
from two to three once it has been. Letting one go is free and leaves no record at all;
serving one takes an hour and records its outcome: no ledger, no trust, no stock, and no promise kept for the shop's
colouring."""
from dataclasses import replace

import pytest

from gotobeds_app.engine import (SERVE_HOURS, Make, Next, Refused, Serve, Slot, Visit, Wait, apply, counter, is_customer,
                                 new_game, promises_kept, replay, slot_beats)
from gotobeds_app.minigames.diagnosis import winners
from gotobeds_app.services import shipped

LIB = shipped()
WORLD = LIB.world()
POOL = LIB.content.customers
DAY_ONE = (Serve("bryony_gran_tired", "bryony_sleepless", "sleep_tea"), Make("sleep_tea", "bryony_gran_tired"), Next())
"""Bryony served, her tea made for her (making's First), Ebba's label read."""


def test_every_played_day_before_the_endings_writes_its_morning_count_and_no_afternoon_has_any() -> None:
    written = {d.day: (dict(d.customers), dict(d.customers_taught)) for d in LIB.content.days.played}
    assert written[1] == ({Slot.MORNING: 1}, {}) and written[4] == written[41] == ({Slot.MORNING: 3}, {})
    assert written[46] == ({Slot.MORNING: 2}, {Slot.MORNING: 3})
    assert all(Slot.AFTERNOON not in c and Slot.AFTERNOON not in t for c, t in written.values())
    assert POOL is not None and POOL.taught == "keeping", "the rise waits on the second working, the keeping"


def test_mornings_rise_to_three_only_after_the_night_the_keeping_was_first_done() -> None:
    day = replace(new_game(1, WORLD), day=46)
    untaught = [b for b in slot_beats(day, WORLD, 46, Slot.MORNING) if is_customer(WORLD, b)]
    kept = replace(day, workings=((10, "keeping"),))
    taught = [b for b in slot_beats(kept, WORLD, 46, Slot.MORNING) if is_customer(WORLD, b)]
    released = replace(day, workings=((10, "releasing"),))
    assert (len(untaught), len(taught)) == (2, 3)
    assert len([b for b in slot_beats(released, WORLD, 46, Slot.MORNING) if is_customer(WORLD, b)]) == 2, "only the keeping"
    late = replace(day, workings=((46, "keeping"),))
    assert len([b for b in slot_beats(late, WORLD, 46, Slot.MORNING) if is_customer(WORLD, b)]) == 2, "a night after the morning"


def test_a_customer_served_is_no_promise_kept_for_the_shops_colouring() -> None:
    state = new_game(1, WORLD)
    for command in DAY_ONE:
        state = apply(state, command, WORLD)
    visit = WORLD.content.visit_by_id[counter(state, WORLD) or ""]
    answer = winners(LIB.cases[visit.case or ""])[0]
    served = apply(state, Serve(visit.id, answer.condition, answer.remedy), WORLD)
    assert promises_kept(served, WORLD) == promises_kept(state, WORLD) and len(served.results) == len(state.results) + 1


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


def test_letting_a_customer_go_records_nothing_and_serving_one_records_only_its_outcome() -> None:
    state = new_game(1, WORLD)
    for command in DAY_ONE:
        state = apply(state, command, WORLD)
    visit = WORLD.content.visit_by_id[counter(state, WORLD) or ""]
    gone = apply(state, Next(), WORLD)
    assert (gone.results, gone.ledger, gone.stock, gone.trust) == (state.results, state.ledger, state.stock, state.trust)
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


def test_the_pool_draws_from_four_families_of_two_feature_readings_the_villagers_share() -> None:
    assert POOL is not None
    cases = {WORLD.content.visit_by_id[c.visit].case for c in POOL.pool}
    assert all(len(LIB.cases[c or ""].features) == 2 for c in cases)
    features = {tuple(f.id for f in LIB.cases[c or ""].features) for c in cases}
    assert len(features) == 4 < len(cases), "each family's feature table is met in several readings"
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
    family = {v.id: tuple(f.id for f in LIB.cases[v.case or ""].features) for v in visits}
    out = [] if 0.25 <= len(right) / len(visits) <= 0.40 else [f"{len(right)} of {len(visits)} ask right"]
    out += [f"no family {f} asks right" for f in sorted(set(family.values()) - {family[v.id] for v in right})]
    return out + [f"{w} never asks right" for w in sorted({v.villager for v in visits} - {v.villager for v in right})]


def test_about_a_third_of_the_pool_asks_for_the_right_remedy_across_every_family_and_villager() -> None:
    assert POOL is not None
    visits = [WORLD.content.visit_by_id[c.visit] for c in POOL.pool]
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
