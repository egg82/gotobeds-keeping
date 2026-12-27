"""Lettice's two cups say what the drink costs before it is promised: every jar label, and nothing on the cup returned. A
wrong number looks like a right one. That drinking blanks them all is `tests/ending_contract/test_sent_home_forgetting.py`."""
from dataclasses import replace

from gotobeds_app import engine
from gotobeds_app.api.counter_views import counter_view
from gotobeds_app.services import shipped

WORLD = shipped().world()


def test_the_drink_shows_every_label_it_blanks_and_the_other_cup_none() -> None:
    state = engine.State(seed=1, day=121, slot=engine.Slot.AFTERNOON, hours_left=engine.SLOT_HOURS[engine.Slot.AFTERNOON],
                         turn=0)
    state = replace(state, trust=(("lettice", 3),), met=("lettice",))
    while engine.counter(state, WORLD) != "lettice_offers_cups":
        state = engine.apply(state, engine.Next(), WORLD)
    view = counter_view(state, WORLD)
    assert view is not None
    assert [(p.pick, p.blanks) for p in view.picks or []] == [("cups_kept", len(WORLD.content.recipes)), ("cups_returned", None)]
