"""On a day the `no_tea` sign shows, Cobb's scenes open on the sign's own line, not the cup offered and declined (#725,
docs/decisions/marsh.md, "The no-tea sign and Cobb's cup"). States are built from the shipped content: workings on the
nights before the chalk stick it, so the ladder stands at a stage on the Thursday.
The cup says "as he always does", so it plays only once he has called before (#1026)."""
from dataclasses import replace

from gotobeds_app import engine
from gotobeds_app.engine import World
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


def _cup_days(world: World, called_before: bool) -> list[int]:
    """The played days whose afternoon, with no working done, says the cup line."""
    results = (("cobb_introduced", "seen"),) if called_before else ()
    found: list[int] = []
    for day in sorted(world.content.played_by_day):
        state = replace(on(day), slot=engine.Slot.AFTERNOON, hours_left=4, beat=0, results=results, met=("cobb",) if called_before else ())
        view = counter_view(state, world)
        if view is not None and CUP in [x.id for x in view.lines]:
            found.append(day)
    return found


def test_the_cup_does_not_play_on_his_first_visit() -> None:
    assert _cup_days(library().world(), called_before=False) == []


def test_the_cup_plays_on_a_later_visit() -> None:
    assert _cup_days(library().world(), called_before=True), "the probe sees the cup where it shows"


def test_a_cup_scene_without_the_called_before_gate_plays_on_the_first_visit() -> None:
    """The control: with the gate taken off a scene that says the cup, the first-visit check goes red."""
    world = library().world()
    scenes = tuple(replace(s, when=None) if CUP in s.lines and s.id == "cobb_call_saltcote" else s for s in world.content.scenes)
    planted = World(world.calendar, replace(world.content, scenes=scenes), world.cases)
    assert _cup_days(planted, called_before=False) != []
