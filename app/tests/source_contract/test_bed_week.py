"""The herb bed's weekly yield (`engine/supply/bed.py`) on the shipped bed, day 1 a Monday: it grows its `brings` once a
week from Monday, an untended week waits in the bed up to its cap, a second tending in a week is refused and brings
nothing, a week's tending shares a day with a cart lot, and how much a week brings is the data's `brings` (two each, W2;
three, W3), and what the sourcing view says of the week."""
from dataclasses import replace
from datetime import date

import pytest

from gotobeds_app.api.views.sourcing import sourcing_view
from gotobeds_app.api.views.sources import need_views
from gotobeds_app.engine import Refused, Slot, Source, State, World, apply, new_game
from tests.sim_contract.lib import library
from tests.source_contract import build as sb

PLANTS = ("valerian", "sage", "comfrey", "bog_myrtle", "angelica")


def _world(each: int | None = None) -> World:
    world = library().world()
    if each is None:
        return world
    sourcing = tuple(replace(s, brings=tuple((x, each) for x, _ in s.brings)) if s.id == "herb_bed" else s
                     for s in world.content.sourcing)
    return replace(world, content=replace(world.content, sourcing=sourcing))


def _tend(state: State, world: World, day: int) -> State:
    """Tends the bed on `day`'s afternoon from an empty shelf, so the result is what the bed brought."""
    bed = next(s.id for s in world.content.sourcing if s.supply.kind == "herb_bed")
    return apply(replace(state, day=day, slot=Slot.AFTERNOON, hours_left=4, stock=()), Source(bed), world)


def _held(state: State) -> dict[str, int]:
    return {x: state.held(x) for x in PLANTS}


def test_a_week_brings_the_data_s_count_of_each_plant() -> None:
    assert _world().content.sourcing[0].brings == tuple((x, 3) for x in PLANTS)
    assert _held(_tend(new_game(1, _world()), _world(), 1)) == dict.fromkeys(PLANTS, 3)
    assert _held(_tend(new_game(1, _world(2)), _world(2), 1)) == dict.fromkeys(PLANTS, 2)


def test_the_bed_grows_again_on_monday_and_not_before() -> None:
    world = _world(2)
    monday = _tend(new_game(1, world), world, 1)
    with pytest.raises(Refused, match="already_bought"):
        _tend(monday, world, 7)
    assert _held(_tend(monday, world, 8)) == dict.fromkeys(PLANTS, 2)
    assert _tend(monday, world, 8).bought == (("herb_bed", 1), ("herb_bed", 8))


def test_the_week_turns_on_monday_when_day_one_is_not_one() -> None:
    world = sb.world()
    world = replace(world, calendar=replace(world.calendar, first_day=date(2026, 2, 4)))
    assert world.calendar.date_of(6).weekday() == 0
    wednesday = _tend(new_game(1, world), world, 1)
    with pytest.raises(Refused, match="already_bought"):
        _tend(wednesday, world, 5)
    assert _tend(wednesday, world, 6).held("fern") == 2


def test_a_second_tending_in_the_week_is_refused_and_brings_nothing() -> None:
    world = _world()
    once = _tend(new_game(1, world), world, 3)
    with pytest.raises(Refused, match="already_bought"):
        apply(once, Source("herb_bed"), world)
    assert _held(once) == dict.fromkeys(PLANTS, 3) and once.bought == (("herb_bed", 3),)


def test_an_untended_week_waits_in_the_bed_up_to_the_cap() -> None:
    world = _world(1)
    first = _tend(new_game(1, world), world, 1)
    assert _held(_tend(first, world, 15)) == dict.fromkeys(PLANTS, 2), "two weeks begun since, one each"
    assert _held(_tend(first, world, 29)) == dict.fromkeys(PLANTS, 3), "four weeks, held to the cap"
    assert _held(_tend(new_game(1, world), world, 22)) == dict.fromkeys(PLANTS, 3), "never tended: every week so far"


def test_a_week_s_tending_shares_a_day_with_a_cart_lot() -> None:
    world = _world()
    state = replace(new_game(1, world), day=2, slot=Slot.AFTERNOON, hours_left=4, stock=(("sage", 1),))
    after = apply(apply(state, Source("cart_spirits", "sage"), world), Source("herb_bed"), world)
    assert after.bought == (("cart_spirits", 2), ("herb_bed", 2))
    assert after.held("spirits") == 1 and _held(after) == dict.fromkeys(PLANTS, 3)


def test_the_view_says_whether_the_bed_was_tended_this_week() -> None:
    world = _world()
    week = {v.id: v.tended_this_week for v in sourcing_view(replace(new_game(1, world), day=2, slot=Slot.AFTERNOON), world)}
    assert week["herb_bed"] is False and week["cart_spirits"] is None
    tended = _tend(new_game(1, world), world, 3)
    assert {v.id: v.tended_this_week for v in sourcing_view(tended, world)}["herb_bed"] is True
    assert {v.id: v.tended_this_week for v in sourcing_view(replace(tended, day=8), world)}["herb_bed"] is False


def test_a_need_s_bed_source_carries_the_beds_week() -> None:
    world = _world()
    tended = _tend(new_game(1, world), world, 3)

    def bed_flags(state: State) -> set[bool | None]:
        return {s.tended_this_week for n in need_views(state, world, tuple((x, 1) for x in PLANTS)) for s in n.sources if s.kind == "herb_bed"}

    assert bed_flags(tended) == {True}
    assert bed_flags(replace(tended, day=8)) == {False}
    others = {s.tended_this_week for n in need_views(tended, world, (("spirits", 1),)) for s in n.sources if s.kind != "herb_bed"}
    assert others <= {None}
