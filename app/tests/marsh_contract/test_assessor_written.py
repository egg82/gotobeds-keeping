"""The weighing writes down the first rare ingredient the shelves hold, and the notice cites the same one (#755,
docs/decisions/marsh.md, "The weighing writes down a rare item"). States are built from the shipped content on Cobb's
Thursdays: day 11 is a weighing, day 18 with two keepings a notice."""
from dataclasses import replace

import pytest

from gotobeds_app import engine
from gotobeds_app.api.counter_views import counter_view
from gotobeds_app.content import check_content
from tests.marsh_contract.build import on
from tests.sim_contract.lib import library

WEIGH, NOTICE = "cobb_weighs", "cobb_notice"
FOUND, FOUND_SAID, CITED = "cobb_weigh_found", "cobb_weigh_found_said", "cobb_notice_cited"


def _at(day: int, keepings: tuple[int, ...], scene: str, stock: tuple[tuple[str, int], ...]) -> engine.State:
    """Cobb's Thursday `day`, its afternoon, walked on to `scene` at the counter with `stock` on the shelves."""
    world = library().world()
    state = replace(on(day, keepings), slot=engine.Slot.AFTERNOON, hours_left=4, beat=0, results=(("cobb_introduced", "seen"),),
                    met=("cobb",), stock=stock)
    while engine.counter(state, world) != scene:
        state = engine.apply(state, engine.Next(), library().world())
    return state


def _says(state: engine.State) -> dict[str, str]:
    view = counter_view(state, library().world())
    assert view is not None
    return {x.id: "".join(s.text for s in x.spans) for x in view.lines}


def test_the_notice_cites_what_was_written_though_it_was_sold_since() -> None:
    world = library().world()
    weighed = engine.apply(_at(11, (2,), WEIGH, (("sundew", 1),)), engine.Next(), world)
    later = replace(on(18, (2, 8)), slot=engine.Slot.AFTERNOON, hours_left=4, beat=0, results=weighed.results, met=("cobb",), stock=())
    while engine.counter(later, world) != NOTICE:
        later = engine.apply(later, engine.Next(), world)
    says = _says(later)
    ids = list(says)
    assert ids.index("cobb_notice_door") + 1 == ids.index(CITED) and ids.index(CITED) + 1 == ids.index("cobb_notice_text")
    assert says[CITED].startswith("When I last called, I wrote down your sundew, which the ledger did not account for.")


def test_a_notice_after_a_weighing_that_wrote_nothing_cites_nothing() -> None:
    world = library().world()
    weighed = engine.apply(_at(11, (2,), WEIGH, (("cold_eel", 1),)), engine.Next(), world)
    later = replace(on(18, (2, 8)), slot=engine.Slot.AFTERNOON, hours_left=4, beat=0, results=weighed.results, met=("cobb",),
                    stock=(("sundew", 1),))
    while engine.counter(later, world) != NOTICE:
        later = engine.apply(later, engine.Next(), world)
    assert list(_says(later)) == ["cobb_notice_door", "cobb_notice_text"]


def test_a_found_line_after_a_line_the_scene_lacks_is_a_content_problem() -> None:
    world = library().world()
    law = world.content.assessor
    assert law is not None and law.stages[0].found is not None
    bad = replace(law.stages[0], found=replace(law.stages[0].found, after="no_such_line"))
    found = {(p.where, p.reason) for p in check_content(replace(world.content, assessor=replace(law, stages=(bad, *law.stages[1:]))), world.calendar, {})}
    assert ("assessor.stages[0].found.after", "unknown_id") in found


def test_a_rare_ingredient_with_no_said_name_is_not_content() -> None:
    from gotobeds_app.engine.content.error import ContentFormatError
    from gotobeds_app.engine.content.parse_entries import ingredient_from_data
    base = {"id": "x", "name": "X", "from": [{"kind": "herb_bed"}], "source": "design"}
    assert ingredient_from_data({**base, "rare": 1, "said": "x"}).said == "x"
    for bad in ({**base, "rare": 1}, {**base, "said": "x"}, {**base, "rare": True, "said": "x"}, {**base, "rare": 0, "said": "x"}):
        with pytest.raises(ContentFormatError):
            ingredient_from_data(bad)


def test_letting_the_slot_end_over_the_weighing_writes_the_item_the_preview_expects() -> None:
    from gotobeds_app.sim.previews import check_end_slot
    world = library().world()
    before = _at(11, (2,), WEIGH, (("sundew", 1),))
    preview, after = engine.preview_end_slot(before, world), engine.apply(before, engine.EndSlot(), world)
    assert [r for r in after.results if r[0] == WEIGH] == [(WEIGH, "sundew"), (WEIGH, "seen")]
    assert check_end_slot(before, after, preview, world) == []
    assert check_end_slot(before, replace(after, results=tuple(r for r in after.results if r != (WEIGH, "sundew"))), preview, world)
