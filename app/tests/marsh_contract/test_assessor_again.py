"""A stage played before plays its again-scenes in order, and its found lines key on what its previous showing recorded
(#970; docs/decisions/marsh.md, "The weighing writes down a rare item"). The shipped weighing is given two again-scenes
and a line each for the same item and a new one; day 11 is a weighing."""
from dataclasses import replace
from typing import Any

import pytest

from gotobeds_app import engine
from gotobeds_app.api.counter_views import counter_view
from gotobeds_app.api.views.assessor import assessor_view
from gotobeds_app.content import check_content
from gotobeds_app.engine.content.assessor import Again, assessor_from_data
from gotobeds_app.engine.content.error import ContentFormatError
from gotobeds_app.engine.content.parse_entries import line_from_data
from tests.marsh_contract.build import on
from tests.sim_contract.lib import library

WEIGH, FORM, SCALES, SIGNED, SIGNED_ITEM = "cobb_weighs", "cobb_weigh_form", "cobb_weigh_scales", "cobb_weigh_signed", "cobb_weigh_signed_item"
FOUND = ["cobb_weigh_found", "cobb_weigh_found_said"]
SAME, NEW = "test_found_same", "test_found_new"


def _line(ident: str, spans: list[dict[str, str]], speaker: str = "cobb") -> engine.Line:
    return line_from_data({"id": ident, "speaker": speaker, "mood": "neutral", "source": "draft", "spans": spans})


def _world(again_lines: tuple[str, ...] = (FORM, SIGNED), same_speaker: str = "cobb") -> engine.World:
    world = library().world()
    content, law = world.content, world.content.assessor
    assert law is not None
    weighs = law.stages[0]
    assert weighs.found is not None
    swap = ((SIGNED, SIGNED_ITEM),)
    stage = replace(weighs, again=(Again(again_lines, FORM, swap), Again((SCALES, SIGNED), SCALES, swap)),
                    found=replace(weighs.found, same=(SAME,), new=(NEW,)))
    lines = (_line(SAME, [{"text": "The "}, {"text": "x", "fills": "item"}, {"text": " again."}], same_speaker),
             _line(NEW, [{"text": "Last time, the "}, {"text": "x", "fills": "item_before"}, {"text": ". Today, the "},
                         {"text": "y", "fills": "item"}, {"text": "."}]))
    return replace(world, content=replace(content, assessor=replace(law, stages=(stage, *law.stages[1:])), lines=(*content.lines, *lines)))


def _weighing(world: engine.World, before: tuple[str | None, ...], stock: tuple[tuple[str, int], ...]) -> engine.State:
    """Day 11's weighing at the counter after earlier weighings that wrote `before` (None: nothing), with `stock` held."""
    rows = tuple(r for x in before for r in ((() if x is None else ((WEIGH, x),)) + ((WEIGH, "seen"),)))
    state = replace(on(11, (2,)), slot=engine.Slot.AFTERNOON, hours_left=4, beat=0, results=(("cobb_introduced", "seen"), *rows),
                    met=("cobb",), stock=stock)
    while engine.counter(state, world) != WEIGH:
        state = engine.apply(state, engine.Next(), world)
    return state


def _says(world: engine.World, before: tuple[str | None, ...], stock: tuple[tuple[str, int], ...]) -> dict[str, str]:
    view = counter_view(_weighing(world, before, stock), world)
    assert view is not None
    return {x.id: "".join(s.text for s in x.spans) for x in view.lines}


def test_a_first_showing_plays_the_scene_and_later_ones_walk_the_again_list_with_the_last_repeating() -> None:
    world, salt = _world(), (("salt", 1),)
    assert list(_says(world, (), salt)) == [SCALES, FORM, SIGNED]
    assert list(_says(world, (None,), salt)) == [FORM, SIGNED]
    assert list(_says(world, (None, None), salt)) == [SCALES, SIGNED]
    assert list(_says(world, (None, None, None, None), salt)) == [SCALES, SIGNED]


def test_an_again_scene_adds_the_found_lines_after_its_own_line_and_swaps_its_own_closing_line() -> None:
    world = _world()
    assert list(_says(world, (None,), (("sundew", 1),))) == [FORM, *FOUND, SIGNED_ITEM]
    assert list(_says(world, (None, None), (("sundew", 1),))) == [SCALES, *FOUND, SIGNED_ITEM]


def test_the_found_lines_key_on_what_the_stages_previous_showing_wrote() -> None:
    world = _world()
    assert _says(world, ("sundew",), (("sundew", 1),))[SAME] == "The sundew again."
    assert _says(world, ("sundew", "spirits"), (("sundew", 1), ("spirits", 1)))[SAME] == "The spirits again."
    assert _says(world, ("sundew",), (("horse_chestnut", 2),))[NEW] == "Last time, the sundew. Today, the horse chestnuts."
    assert list(_says(world, ("sundew", None), (("sundew", 1),)))[1:3] == FOUND
    assert list(_says(world, (), (("sundew", 1),)))[2:4] == FOUND


def test_the_state_block_reads_the_showing_it_describes_once_it_is_seen() -> None:
    world = _world()
    after = engine.apply(_weighing(world, ("sundew",), (("horse_chestnut", 1),)), engine.Next(), world)
    view = assessor_view(after, world)
    assert view is not None and view.last_visit is not None
    says = {x.id: "".join(s.text for s in x.spans) for x in view.last_visit.lines}
    assert list(says) == [FORM, NEW, SIGNED_ITEM]
    assert says[NEW] == "Last time, the sundew. Today, the horse chestnuts."


def test_again_and_found_lines_are_checked_and_heard_like_the_scenes_own() -> None:
    world = _world((FORM, "no_such_line"), same_speaker="wat")
    found = {(p.where, p.reason) for p in check_content(world.content, world.calendar, {})}
    assert ("assessor.stages[0].again[0].lines[1]", "unknown_id") in found
    assert ("assessor.stages[0].found:" + SAME, "wrong_speaker") in found
    assert (f"lines[{len(world.content.lines) - 1}]", "unused_line") not in found


@pytest.mark.parametrize("again", [
    [{"lines": ["a", "c"]}],
    [{"lines": ["a", "c"], "after": "b"}],
    [{"lines": ["a", "c"], "after": "a", "instead": {"b": "d"}}],
    [{"lines": [], "after": "a"}],
], ids=["no after beside found", "after not among its lines", "instead of a line it lacks", "no lines"])
def test_an_again_scene_that_cannot_place_its_lines_is_not_content(again: list[dict[str, Any]]) -> None:
    stage = {"id": "s", "name": "n", "label": "l", "level": 1, "scene": "x", "source": "design", "writes": True,
             "found": {"after": "a", "lines": ["b"], "same": ["e"], "new": ["f"]}}
    base: dict[str, Any] = {"visits_on": "cobb", "signs": [], "source": "design"}
    assert assessor_from_data({**base, "stages": [{**stage, "again": [{"lines": ["a", "c"], "after": "a", "instead": {"c": "d"}}]}]})
    with pytest.raises(ContentFormatError):
        assessor_from_data({**base, "stages": [{**stage, "again": again}]})
    bare = {k: v for k, v in stage.items() if k not in ("writes", "found")}
    with pytest.raises(ContentFormatError):
        assessor_from_data({**base, "stages": [{**bare, "again": [{"lines": ["a"], "after": "a"}]}]})
