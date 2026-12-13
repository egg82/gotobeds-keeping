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
SIGNED_ITEM = "cobb_weigh_signed_item"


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


def test_the_weighing_writes_down_the_rare_item_held() -> None:
    says = _says(_at(11, (2,), WEIGH, (("cold_eel", 1), ("sundew", 2))))
    ids = list(says)
    assert ids.index("cobb_weigh_form") + 1 == ids.index(FOUND) and ids.index(FOUND_SAID) + 1 == ids.index(SIGNED_ITEM)
    assert says[FOUND].endswith("then writes the sundew on his form in a column of its own.")
    assert says[FOUND_SAID].startswith("Your ledger does not account for the sundew, so")


@pytest.mark.parametrize(("item", "said"), [("sundew", "the sundew"), ("horse_chestnut", "the horse chestnuts"),
                                            ("spirits", "the spirits"), ("camphor", "the camphor")])
def test_the_found_lines_read_for_every_rare_item(item: str, said: str) -> None:
    says = _says(_at(11, (2,), WEIGH, ((item, 1),)))
    assert says["cobb_weigh_scales"] == ("He takes a pair of brass scales out of his coat and weighs everything on your top shelf, "
                                         "writing each one down before he lifts the next.")
    assert says[FOUND] == (f"He stops at one he can't find in your ledger, sets it on the scales twice, then writes {said} on his "
                           "form in a column of its own.")
    assert says[FOUND_SAID] == (f"Your ledger does not account for {said}, so I must write it down. Where it came from is not my "
                                "business. That your ledger cannot say is.")


def test_the_first_rare_item_in_data_order_is_the_one_written() -> None:
    both = _says(_at(11, (2,), WEIGH, (("horse_chestnut", 2), ("sundew", 1))))
    only = _says(_at(11, (2,), WEIGH, (("horse_chestnut", 2),)))
    assert " the sundew on his form" in both[FOUND]
    assert " the horse chestnuts on his form" in only[FOUND]


def test_with_no_rare_item_held_the_weighing_plays_as_it_did() -> None:
    says = _says(_at(11, (2,), WEIGH, (("cold_eel", 1), ("salt", 3))))
    assert list(says) == ["cobb_weigh_scales", "cobb_weigh_form", "cobb_weigh_signed"]


def test_the_item_is_written_in_the_weighings_own_result() -> None:
    world = library().world()
    after = engine.apply(_at(11, (2,), WEIGH, (("sundew", 1), ("horse_chestnut", 1))), engine.Next(), world)
    assert [r for r in after.results if r[0] == WEIGH] == [(WEIGH, "sundew"), (WEIGH, "seen")]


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
