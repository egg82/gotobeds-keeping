"""On a day the `no_tea` sign shows, Cobb's scenes open on the sign's own line, not the cup offered and declined (#725,
docs/decisions/marsh.md, "The no-tea sign and Cobb's cup"). States are built from the shipped content: workings on the
nights before the chalk stick it, so the ladder stands at a stage on the Thursday."""
from dataclasses import replace

from gotobeds_app import engine
from gotobeds_app.content import check_content
from gotobeds_app.api.counter_views import counter_view
from gotobeds_app.api.views.assessor import assessor_view
from tests.marsh_contract.build import on
from tests.sim_contract.lib import library

SIGN, CUP = "sign_no_tea", "cobb_call_cup"


def _afternoon(day: int, keepings: tuple[int, ...]) -> engine.State:
    """The shipped calendar's Thursday `day`, its afternoon, Cobb already introduced."""
    state = replace(on(day, keepings), slot=engine.Slot.AFTERNOON, hours_left=4, beat=0, results=(("cobb_introduced", "seen"),), met=("cobb",))
    return state


def _opening(state: engine.State) -> tuple[str, str, list[str]]:
    world = library().world()
    view = counter_view(state, world)
    assert view is not None
    return view.beat, view.lines[0].id, [x.id for x in view.lines]


def test_a_placed_call_opens_on_the_sign_while_it_shows() -> None:
    state = _afternoon(25, (2, 8, 15))
    view = assessor_view(state, library().world())
    assert view is not None and "no_tea" in [g.id for g in view.signs], "the plaque shows the sign"
    beat, first, ids = _opening(state)
    assert beat == "cobb_call_saltcote" and first == SIGN and CUP not in ids and ids.count(SIGN) == 1


def test_a_placed_call_opens_on_the_cup_while_no_sign_shows() -> None:
    beat, first, ids = _opening(_afternoon(25, ()))
    assert beat == "cobb_call_saltcote" and first == CUP and SIGN not in ids


def test_the_call_on_a_stage_day_opens_on_the_sign() -> None:
    beat, first, ids = _opening(_afternoon(18, (2, 8)))
    assert beat == "cobb_calls" and first == SIGN and CUP not in ids


def test_a_sign_standing_in_for_a_line_nobody_has_is_a_content_problem() -> None:
    world = library().world()
    law = world.content.assessor
    assert law is not None
    bad = replace(law, signs=(replace(law.signs[0], instead_of="no_such_line"), *law.signs[1:]))
    found = {(p.where, p.reason) for p in check_content(replace(world.content, assessor=bad), world.calendar, {})}
    assert ("assessor.signs[0].instead_of", "unknown_id") in found
