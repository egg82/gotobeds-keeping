"""A sourcing's `cap`: the bed brings only what keeps the held total of its plants within it, the room going to what is
held least, ties in content order; a shelf over the cap gets nothing and loses nothing; the offer shows what comes."""
from dataclasses import replace
from typing import Any

import pytest

from gotobeds_app.engine import ContentFormatError, Source, State, apply, content_from_data, offers

from tests.source_contract import build as sb
from tests.visits_contract import build as vb

CAPPED: list[dict[str, Any]] = [{**sb.SOURCING[0], "cap": 3}, *sb.SOURCING[1:]]
W = sb.world(sourcing=CAPPED)


def _holding(state: State, **held: int) -> State:
    return replace(state, stock=tuple(sorted({**dict(state.stock), **held}.items())))


def test_an_empty_shelf_takes_the_whole_bring_when_it_fits() -> None:
    after = apply(vb.place(W, 1, "afternoon"), Source("bed"), W)
    assert (after.held("root"), after.held("fern")) == (1, 2)


def test_a_bring_past_the_cap_is_cut_to_the_room_left() -> None:
    after = apply(_holding(vb.place(W, 1, "afternoon"), root=1), Source("bed"), W)
    assert after.held("root") + after.held("fern") == 3


def test_the_room_goes_to_what_is_held_least_first() -> None:
    after = apply(_holding(vb.place(W, 1, "afternoon"), root=2), Source("bed"), W)
    assert (after.held("root"), after.held("fern")) == (2, 1)


def test_ties_go_in_content_order() -> None:
    world = sb.world(sourcing=[{**sb.SOURCING[0], "cap": 1}, *sb.SOURCING[1:]])
    after = apply(vb.place(world, 1, "afternoon"), Source("bed"), world)
    assert (after.held("root"), after.held("fern")) == (1, 0)


def test_a_shelf_over_the_cap_gets_nothing_and_loses_nothing() -> None:
    before = _holding(vb.place(W, 1, "afternoon"), root=4, fern=1)
    after = apply(before, Source("bed"), W)
    assert after.stock == before.stock and after.hours_left == before.hours_left - 2


def test_the_offer_shows_what_the_bring_is_cut_to() -> None:
    state = _holding(vb.place(W, 1, "afternoon"), root=2)
    bed = next(o for o in offers(state, W) if o.sourcing.id == "bed")
    assert bed.brings == (("root", 0), ("fern", 1))


def test_without_a_cap_the_offer_shows_the_whole_bring() -> None:
    world = sb.world()
    bed = next(o for o in offers(_holding(vb.place(world, 1, "afternoon"), root=9), world) if o.sourcing.id == "bed")
    assert bed.brings == (("root", 1), ("fern", 2))


@pytest.mark.parametrize("change", [{"cap": 0}, {"cap": True}, {"cap": 2, "arrives_in_days": 1}])
def test_a_bad_cap_is_refused_at_load(change: dict[str, Any]) -> None:
    with pytest.raises(ContentFormatError):
        content_from_data(sb.content_data(sourcing=[{**sb.SOURCING[0], **change}, *sb.SOURCING[1:]]))
