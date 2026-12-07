"""Lettice's two cups as the counter serves them: both picks, the drink's memories on the one that promises it, and what
each pick makes someone say. Each pick's own line shows her go, so no exit follows it; letting her go unanswered has one."""
from dataclasses import replace

from gotobeds_app import engine
from gotobeds_app.api.counter_views import counter_view
from gotobeds_app.api.views.said import said_lines
from gotobeds_app.services import shipped

WORLD = shipped().world()


def _at_cups() -> engine.State:
    state = engine.State(seed=1, day=120, slot=engine.Slot.AFTERNOON, hours_left=engine.SLOT_HOURS[engine.Slot.AFTERNOON],
                         turn=0)
    state = replace(state, trust=(("lettice", 3),), met=("lettice",))
    while engine.counter(state, WORLD) != "lettice_offers_cups":
        state = engine.apply(state, engine.Next(), WORLD)
    return state


def test_the_cups_offer_both_picks_and_the_drink_shows_every_label_it_blanks() -> None:
    view = counter_view(_at_cups(), WORLD)
    assert view is not None and view.kind == "ask" and not view.declinable
    assert [(p.pick, p.blanks) for p in view.picks or []] == [("cups_kept", len(WORLD.content.recipes)), ("cups_returned", None)]
    assert view.lines[-1].id == "lettice_cups_choose"


def test_each_pick_says_its_lines_and_her_going_with_no_exit_after() -> None:
    before = _at_cups()
    for pick, said in (("cups_kept", ["lettice_cups_kept"]), ("cups_returned", ["lettice_cups_returned", "lettice_cups_carried"])):
        command = engine.Choose("lettice_offers_cups", pick)
        lines, meets = said_lines(before, engine.apply(before, command, WORLD), command, WORLD)
        assert ([x.id for x in lines], meets) == (said, "neither"), pick
    left = said_lines(before, engine.apply(before, engine.EndSlot(), WORLD), engine.EndSlot(), WORLD)[0]
    assert [x.id for x in left] == ["lettice_offers_cups_goes_left"]
