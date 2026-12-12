"""Bryony's routes (`engine/supply/comes.py`, docs/decisions/trade.md, "Bryony walks the route you pick"): a route's
windows parse and bound what it brings by date, a route with nothing in season does not come, her walks stop once she has
asked for a keeping, and the guarantee counts a route as the one sourcing of a picking Wednesday. Shipped content: day 1 is
Mon 2 Feb 2026 less one, so day 115 is Wed 27 May (no sundew yet), day 122 Wed 3 Jun and day 192 Wed 12 Aug."""
from dataclasses import replace

import pytest

from gotobeds_app.engine import (ContentFormatError, Refused, Slot, Source, State, apply, arrivals_for, brings_on, new_game, unsourced,
                                 walks_closed)
from gotobeds_app.engine.content import sourcing_from_data
from gotobeds_app.engine.counter.idle import close, closing_line
from gotobeds_app.engine.supply.comes import comes_in
from gotobeds_app.services import shipped

WORLD = shipped().world()
BY_ID = {s.id: s for s in WORLD.content.sourcing}
HOLT, LODE = BY_ID["route_holt"], BY_ID["route_lode"]
TWO_PLANT = sourcing_from_data({"id": "route_two", "name": "Two", "from": {"kind": "event", "event": "picking"}, "hours": 4,
                                "brings": {"willow_bark": 1, "coltsfoot": 1}, "source": "draft",
                                "windows": {"willow_bark": {"from": "04-15", "to": "09-09"}, "coltsfoot": {"from": "05-01", "to": "07-10"}}})
TWO_PLANT_WORLD = replace(WORLD, content=replace(WORLD.content, sourcing=(*WORLD.content.sourcing, TWO_PLANT)))
OUT_OF_SEASON, FIRST_SUNDEW, AUGUST = 115, 122, 192
TIED = (("ring", "bryony"),)


def _afternoon(day: int, **held: int) -> State:
    return replace(new_game(1, WORLD), day=day, slot=Slot.AFTERNOON, hours_left=4, stock=tuple(held.items()))


def _route(**windows: dict[str, str]) -> dict[str, object]:
    return {"id": "r", "name": "R", "from": {"kind": "event", "event": "picking"}, "hours": 4, "brings": {"willow_bark": 1},
            "windows": windows, "source": "draft"}


def test_windows_parse_to_month_and_day_spans_and_a_span_ending_before_it_starts_is_refused() -> None:
    parsed = sourcing_from_data(_route(willow_bark={"from": "04-15", "to": "09-23"}))
    assert parsed.windows == (("willow_bark", (4, 15), (9, 23)),)
    with pytest.raises(ContentFormatError) as refused:
        sourcing_from_data(_route(willow_bark={"from": "09-23", "to": "04-15"}))
    assert (refused.value.where, refused.value.reason) == ("windows.willow_bark.to", "bad_value")


def test_a_route_brings_each_plant_only_inside_its_own_window() -> None:
    assert [x for x, _ in brings_on(TWO_PLANT_WORLD, TWO_PLANT, AUGUST)] == ["willow_bark"]
    assert [x for x, _ in brings_on(TWO_PLANT_WORLD, TWO_PLANT, FIRST_SUNDEW)] == ["willow_bark", "coltsfoot"]
    assert brings_on(WORLD, LODE, OUT_OF_SEASON) == ()
    assert brings_on(WORLD, LODE, FIRST_SUNDEW) == (("sundew", 1),)


def test_a_route_with_nothing_in_season_does_not_come_and_cannot_be_taken_and_one_in_season_can() -> None:
    assert not comes_in(WORLD, LODE, OUT_OF_SEASON, Slot.AFTERNOON)
    assert comes_in(WORLD, LODE, FIRST_SUNDEW, Slot.AFTERNOON)
    with pytest.raises(Refused, match="not_today"):
        apply(_afternoon(OUT_OF_SEASON), Source("route_lode"), WORLD)
    assert apply(_afternoon(FIRST_SUNDEW), Source("route_lode"), WORLD).held("sundew") == 1
    assert not [a for a in arrivals_for(_afternoon(OUT_OF_SEASON), WORLD, OUT_OF_SEASON) if "sundew" in a.ingredients]


def test_a_route_brings_only_what_is_in_season_when_it_is_taken() -> None:
    after = apply(_afternoon(AUGUST), Source("route_two"), TWO_PLANT_WORLD)
    assert (after.held("willow_bark"), after.held("coltsfoot")) == (1, 0)


def test_her_walks_stop_when_she_has_asked_for_a_keeping_and_no_route_comes() -> None:
    free, tied = _afternoon(FIRST_SUNDEW), replace(_afternoon(FIRST_SUNDEW), asked=TIED)
    assert not walks_closed(free, WORLD, LODE) and walks_closed(tied, WORLD, LODE)
    assert comes_in(WORLD, LODE, FIRST_SUNDEW, Slot.AFTERNOON, free) and not comes_in(WORLD, LODE, FIRST_SUNDEW, Slot.AFTERNOON, tied)
    with pytest.raises(Refused, match="not_today"):
        apply(tied, Source("route_lode"), WORLD)
    assert not [a for a in arrivals_for(tied, WORLD, FIRST_SUNDEW) if "sundew" in a.ingredients]
    assert [a for a in arrivals_for(free, WORLD, FIRST_SUNDEW) if "sundew" in a.ingredients]


def test_the_herb_bed_is_not_a_route_and_stays_open_when_her_walks_have_stopped() -> None:
    assert not walks_closed(replace(_afternoon(FIRST_SUNDEW), asked=TIED), WORLD, BY_ID["herb_bed"])


def test_the_guarantee_counts_a_route_as_the_days_one_sourcing() -> None:
    assert unsourced(WORLD, [("sundew", 1)], OUT_OF_SEASON, FIRST_SUNDEW - 1) == ("sundew",)
    assert unsourced(WORLD, [("sundew", 1)], OUT_OF_SEASON, FIRST_SUNDEW) == ()
    assert unsourced(WORLD, [("sundew", 2)], FIRST_SUNDEW, FIRST_SUNDEW) == ("sundew",)  # one sundew a walk
    assert unsourced(WORLD, [("sundew", 1), ("willow_bark", 1)], FIRST_SUNDEW, FIRST_SUNDEW) == ("sundew", "willow_bark")  # one sourcing a day
    assert unsourced(WORLD, [("sundew", 1), ("willow_bark", 1)], FIRST_SUNDEW, FIRST_SUNDEW + 7) == ()  # the next walk


def _morning(day: int, **fields: object) -> State:
    return replace(new_game(1, WORLD), day=day, slot=Slot.MORNING, hours_left=4, **fields)


def test_the_tied_line_is_said_once_on_the_first_picking_wednesday_after_the_tie_and_never_untied() -> None:
    first, second = 80, 87
    assert closing_line(_morning(first, asked=TIED), WORLD) == "picking_tied"
    said = close(_morning(first, asked=TIED), WORLD)
    assert closing_line(replace(said, day=second), WORLD) != "picking_tied", "said once a save"
    other = closing_line(_morning(first + 4, asked=TIED), WORLD)
    assert other is not None and other != "picking_tied", "a day with no picking: a closing, but not this one"
    assert all(closing_line(_morning(d), WORLD) != "picking_tied" for d in (first, second, 122, 192)), "untied, never"
