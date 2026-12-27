"""The herb bed's weekly yield (`engine/supply/bed.py`) on the shipped bed, day 1 a Monday: it grows its `brings` once a
week from Monday, a second tending in a week is refused, an untended week waits in the bed up to its cap, and what the
sourcing view says of the week."""
from dataclasses import replace

import pytest

from gotobeds_app.api.views.sourcing import sourcing_view
from gotobeds_app.api.views.sources import need_views
from gotobeds_app.engine import Refused, Slot, Source, State, World, apply, new_game
from tests.sim_contract.lib import library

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


def test_the_bed_grows_again_on_monday_and_not_before() -> None:
    world = _world(2)
    monday = _tend(new_game(1, world), world, 1)
    with pytest.raises(Refused, match="already_bought"):
        _tend(monday, world, 7)
    assert _held(_tend(monday, world, 8)) == dict.fromkeys(PLANTS, 2)
    assert _tend(monday, world, 8).bought == (("herb_bed", 1), ("herb_bed", 8))


def test_an_untended_week_waits_in_the_bed_up_to_the_cap() -> None:
    world = _world(1)
    first = _tend(new_game(1, world), world, 1)
    assert _held(_tend(first, world, 15)) == dict.fromkeys(PLANTS, 2), "two weeks begun since, one each"
    assert _held(_tend(first, world, 29)) == dict.fromkeys(PLANTS, 3), "four weeks, held to the cap"
    assert _held(_tend(new_game(1, world), world, 22)) == dict.fromkeys(PLANTS, 3), "never tended: every week so far"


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
