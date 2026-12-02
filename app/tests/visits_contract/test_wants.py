"""Wants on the ledger (`engine/counter/wants.py`): a scene's `wants` puts one up as it is seen; the counter's wait is
offered from it; it holds no slot and never lapses; a make of its recipe or turning it down clears it."""
from dataclasses import replace
from typing import Any

from gotobeds_app.engine import (Decline, EndSlot, Make, Next, Slot, World, apply, blocked_wait, content_from_data, counter,
                                 slot_done)

from tests.visits_contract import build as b
from tests.visits_contract import stocked as s

WANT = {"recipe": "pickle", "event": "thu", "line": "l_want"}


def world(want: dict[str, str] | None = WANT) -> World:
    """s_one on day 1 wants salt for the pickle; salt comes only with Thursday's event (day 4, played: a wait never lands
    on a morning that would pass on its own), and the kept eel is held."""
    data: dict[str, Any] = s.content_data(((1, b.day_of(["s_one"])), (4, b.day_of(["s_two"]))), salt=0)
    data["ingredients"][0]["from"] = [{"kind": "event", "event": "thu"}]
    data["lines"].append({"id": "l_want", "speaker": "shop", "mood": "neutral", "text": "l_want", "source": "draft"})
    for scene in data["scenes"]:
        if scene["id"] == "s_one" and want is not None:
            scene["wants"] = want
    return World(b.calendar(), content_from_data(data), b.cases())


def test_a_scene_puts_its_want_up_as_it_is_seen_and_the_wait_is_offered_from_it() -> None:
    w = world()
    assert counter(b.start(w), w) == "s_one" and b.start(w).wants == ()
    seen = apply(b.start(w), Next(), w)
    assert (seen.wants, seen.ledger) == (("s_one",), ())
    offered = blocked_wait(seen, w)
    assert offered is not None and offered.id == "thu"
    plain = world(None)
    assert blocked_wait(apply(b.start(plain), Next(), plain), plain) is None, "the same stock with no want offers nothing"


def test_a_want_holds_no_slot_and_never_lapses() -> None:
    w = world()
    seen = apply(b.start(w), Next(), w)
    assert slot_done(seen, w)
    later = apply(seen, EndSlot(), w)
    assert later.day == 4 and later.wants == ("s_one",), "the days pass with nothing open, and the want stands"


def test_making_its_recipe_or_turning_it_down_clears_it() -> None:
    w = world()
    seen = apply(b.start(w), Next(), w)
    salted = replace(seen, day=2, stock=(("eel", 1), ("salt", 3), ("tea", 9)))
    assert apply(salted, Make("pickle"), w).wants == (), "made, though the kept eel makes nothing"
    assert apply(replace(salted, slot=Slot.AFTERNOON), Make("brew"), w).wants == ("s_one",), "another recipe leaves it"
    assert apply(seen, Decline("s_one"), w).wants == ()
    assert b.refusal(seen, Decline("s_two"), w) == "not_here"
