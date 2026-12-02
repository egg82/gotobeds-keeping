"""The front room's ordinary customers as shipped (#344): one on day one, after Bryony and making's First, two on day two,
after Josiah's cart, written per played day and none in an afternoon; each brings a two-feature reading from a shared
family. Letting one go leaves no record at all; serving one records its outcome and nothing else: no ledger, no trust,
no stock."""
from dataclasses import replace

import pytest

from gotobeds_app.engine import Make, Next, Serve, Slot, apply, counter, is_customer, new_game, replay, slot_beats
from gotobeds_app.minigames.diagnosis import winners
from gotobeds_app.services import shipped

LIB = shipped()
WORLD = LIB.world()
POOL = LIB.content.customers
DAY_ONE = (Serve("bryony_gran_tired", "bryony_sleepless", "sleep_tea"), Make("sleep_tea", "bryony_gran_tired"), Next())
"""Bryony served, her tea made for her (making's First), Ebba's label read."""


def test_every_played_day_before_the_endings_writes_its_morning_count_and_no_afternoon_has_any() -> None:
    written = {d.day: dict(d.customers) for d in LIB.content.days.played}
    assert (written[1], written[2], written[10], written[15]) == ({Slot.MORNING: 1}, {Slot.MORNING: 2}, {Slot.MORNING: 2},
                                                                  {Slot.MORNING: 3})
    assert all(Slot.AFTERNOON not in w for w in written.values())


@pytest.mark.parametrize("seed", [1, 2, 3, 4])
def test_day_one_brings_one_customer_after_bryony_and_the_label_and_day_two_two_after_the_cart(seed: int) -> None:
    state = new_game(seed, WORLD)
    one = [b for b in slot_beats(state, WORLD, 1, Slot.MORNING) if is_customer(WORLD, b)]
    assert slot_beats(state, WORLD, 1, Slot.MORNING)[:3] == ("bryony_gran_tired", "sleep_tea_label", *one) and len(one) == 1
    two = slot_beats(replace(state, day=2), WORLD, 2, Slot.MORNING)
    assert two[0] == "josiah_cart" and all(is_customer(WORLD, b) for b in two[1:3]) and not is_customer(WORLD, two[3])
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
    log = [*DAY_ONE, Serve(visit.id, answer.condition, answer.remedy)]
    assert replay(1, log, WORLD) == served


def test_the_pool_draws_from_three_families_of_two_feature_readings_the_villagers_share() -> None:
    assert POOL is not None
    cases = {WORLD.content.visit_by_id[c.visit].case for c in POOL.pool}
    assert all(len(LIB.cases[c or ""].features) == 2 for c in cases)
    features = {tuple(f.id for f in LIB.cases[c or ""].features) for c in cases}
    assert len(features) == 3 < len(cases), "each family's feature table is met in several readings"
    by_case = {c: {WORLD.content.visit_by_id[x.visit].villager for x in POOL.pool if WORLD.content.visit_by_id[x.visit].case == c}
               for c in cases}
    assert any(len(v) > 1 for v in by_case.values()), "a reading comes from more than one villager"
