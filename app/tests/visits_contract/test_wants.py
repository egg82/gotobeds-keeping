"""Wants on the ledger (`engine/counter/wants.py`): a scene's `wants` puts one up as it is seen; the counter's wait is
offered from it; waiting on its goods it holds no slot and never lapses; once its recipe can be made it holds the slot
until made, turned down, or the slot is ended with it open, which walks past it for good while its note stays; a make
of its recipe or turning it down clears it."""
from dataclasses import replace
from typing import Any

import pytest

from gotobeds_app.api.views.wall.wants import wants_view
from gotobeds_app.engine import (Decline, EndSlot, Make, Next, Slot, World, apply, blocked_wait, content_from_data, counter,
                                 preview_end_slot, slot_done)
from gotobeds_app.engine.counter.wants import arrived, standing
from gotobeds_app.engine.content.error import ContentFormatError
from gotobeds_app.engine.passing.empty import holding, passes

from tests.visits_contract import build as b
from tests.visits_contract import stocked as s

LINES = {"line": "l_want", "come": "l_come", "now": "l_now", "later": "l_later", "short": "l_short", "let_go": "l_let_go", "decline": "Leave them"}
WANT = {"recipe": "pickle", "event": "thu", **LINES}


def world(want: dict[str, str] | None = WANT) -> World:
    """s_one on day 1 wants salt for the pickle; salt comes only with Thursday's event (day 4, played: a wait never lands
    on a morning that would pass on its own), and the kept eel is held."""
    data: dict[str, Any] = s.content_data(((1, b.day_of(["s_one"])), (4, b.day_of(["s_two"]))), salt=0)
    data["ingredients"][0]["from"] = [{"kind": "event", "event": "thu"}]
    data["lines"] += [{"id": x, "speaker": "shop", "mood": "neutral", "text": x, "source": "draft"} for x in LINES.values()]
    for scene in data["scenes"]:
        if scene["id"] == "s_one" and want is not None:
            scene["wants"] = want
    return World(b.calendar(), content_from_data(data), b.cases())


def salted(w: World) -> Any:
    """Day 2's morning with the want up, the salt in and the pickle known: its recipe can be made now."""
    return replace(apply(b.start(w), Next(), w), day=2, stock=(("eel", 1), ("salt", 3), ("tea", 9)))


def test_a_scene_puts_its_want_up_as_it_is_seen_and_the_wait_is_offered_from_it() -> None:
    w = world()
    assert counter(b.start(w), w) == "s_one" and b.start(w).wants == ()
    seen = apply(b.start(w), Next(), w)
    assert (seen.wants, seen.ledger) == (("s_one",), ())
    offered = blocked_wait(seen, w)
    assert offered is not None and offered.id == "thu"
    plain = world(None)
    assert blocked_wait(apply(b.start(plain), Next(), plain), plain) is None, "the same stock with no want offers nothing"


def test_a_want_waiting_on_its_goods_holds_no_slot_and_never_lapses() -> None:
    w = world()
    seen = apply(b.start(w), Next(), w)
    assert slot_done(seen, w) and holding(seen, w) == () and not arrived(seen, w, standing(seen, w)[0][1])
    later = apply(seen, EndSlot(), w)
    assert later.day == 4 and later.wants == ("s_one",), "the days pass with nothing open, and the want stands"


def test_a_want_whose_recipe_can_be_made_holds_the_slot_and_turning_it_down_frees_it() -> None:
    w = world()
    ready = salted(w)
    assert arrived(ready, w, standing(ready, w)[0][1])
    assert holding(ready, w) == ("s_one",) and not slot_done(ready, w)
    assert slot_done(apply(ready, Decline("s_one"), w), w)
    assert holding(replace(ready, day=1), w) == (), "the recipe not known yet: nothing to make, so nothing held"
    assert holding(replace(ready, slot=Slot.NIGHT), w) == (), "night refuses Make, so nothing held"


def test_ending_the_slot_with_it_open_walks_past_it_for_good_and_its_note_stays() -> None:
    w = world()
    ready = salted(w)
    preview = preview_end_slot(ready, w)
    assert preview.wants == ("s_one",)
    assert not passes(replace(ready, slot=Slot.AFTERNOON), w), "the afternoon is held while the want is not walked past"
    ended = apply(ready, EndSlot(), w)
    assert ended.wants_passed == ("s_one",) and ended.wants == ("s_one",), "walked past, and still on the wall"
    assert (ended.day, ended.slot) == (preview.arrives.day, preview.next_slot) == (4, Slot.MORNING), \
        "day 2's afternoon and night pass on their own, and the skip lands on day 4"
    assert holding(ended, w) == (), "a later day: it never holds again"
    after = apply(ended, Next(), w)
    assert slot_done(after, w) and preview_end_slot(after, w).wants == (), "nothing holds the morning, and no sheet lists it"
    assert apply(after, Decline("s_one"), w).wants == (), "its note can still be turned down"


def test_making_its_recipe_or_turning_it_down_clears_it() -> None:
    w = world()
    seen = apply(b.start(w), Next(), w)
    ready = salted(w)
    assert apply(ready, Make("pickle"), w).wants == (), "made, though the kept eel makes nothing"
    assert apply(replace(ready, slot=Slot.AFTERNOON), Make("brew"), w).wants == ("s_one",), "another recipe leaves it"
    assert apply(seen, Decline("s_one"), w).wants == ()
    assert b.refusal(seen, Decline("s_two"), w) == "not_here"



def test_a_want_with_no_event_has_come_only_once_the_shop_holds_every_input() -> None:
    w, plain = world({k: v for k, v in WANT.items() if k != "event"}), world()
    seen, eel_gone = apply(b.start(w), Next(), w), replace(salted(w), stock=(("salt", 3), ("tea", 9)))
    assert seen.wants == ("s_one",) and not arrived(seen, w, standing(seen, w)[0][1])
    assert arrived(salted(w), w, standing(salted(w), w)[0][1])
    assert not arrived(eel_gone, w, standing(eel_gone, w)[0][1]), "the kept eel short: not come, with no event to wait on"
    with_event = replace(salted(plain), stock=(("salt", 3), ("tea", 9)))
    assert arrived(with_event, plain, standing(with_event, plain)[0][1]), "with an event, only the event's goods count"
    view = wants_view(seen, w)[0]
    assert (view.come, view.event, view.event_name, view.arrives) == (False, None, None, None)


def test_a_want_is_turned_down_by_a_label_or_by_a_name_and_never_both_or_neither() -> None:
    by_name = {k: v for k, v in WANT.items() if k != "decline"} | {"who": "Nan"}
    w = world(by_name)
    assert [(v.decline, v.who) for v in wants_view(apply(b.start(w), Next(), w), w)] == [(None, "Nan")]
    labelled = world()
    assert [(v.decline, v.who) for v in wants_view(apply(b.start(labelled), Next(), labelled), labelled)] == [("Leave them", None)]
    for bad in ({**WANT, "who": "Nan"}, {k: v for k, v in WANT.items() if k != "decline"}):
        with pytest.raises(ContentFormatError):
            world(bad)
