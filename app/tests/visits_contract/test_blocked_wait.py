"""The wait the settled counter offers (`engine/supply/blocked.py`): only with something on the ledger blocked on an
arrival the calendar's own waits can reach, never for stock alone or with someone at the counter, and the arrival that
comes first. Wants: `test_wants.py`."""
from dataclasses import replace
from typing import Any

import pytest

from gotobeds_app.engine import Next, Serve, Slot, State, WaitFor, World, apply, blocked_wait, content_from_data, counter, slot_done

from tests.visits_contract import build as b
from tests.visits_contract import stocked as s

PLAYED = ((1, b.day_of(["d_three"])), (9, b.day_of(["s_one"])))


def world(salt_from: str = "wed", salt: int = 0, tea: int = 0) -> World:
    """Salt comes only with the `salt_from` event (Wednesday, day 3; Thursday, day 4), and brew makes tea of two."""
    data: dict[str, Any] = s.content_data(PLAYED, tea=tea, salt=salt)
    data["ingredients"][0]["from"] = [{"kind": "event", "event": salt_from}]
    return World(b.calendar(), content_from_data(data), b.cases())


def owing(w: World) -> State:
    """Day one's morning with d_three served, owing tea, and the counter settled."""
    return apply(b.start(w), Serve("d_three", "c1", "r1"), w)


def test_owed_work_short_of_what_an_event_brings_is_offered_the_wait_for_it() -> None:
    w = world()
    state = owing(w)
    assert counter(state, w) is None and slot_done(state, w), "nothing can be done yet"
    offered = blocked_wait(state, w)
    assert offered is not None and offered.preview is not None
    assert (offered.id, offered.preview.arrives.day) == ("wed", 3), "tue comes first but brings nothing"
    later = blocked_wait(owing(world("thu")), world("thu"))
    assert later is not None and later.id == "thu"


def test_no_wait_with_nothing_blocked_nothing_open_or_someone_at_the_counter() -> None:
    stocked = world(salt=2)
    assert blocked_wait(owing(stocked), stocked) is None, "brew can be made now"
    w = world()
    assert counter(b.start(w), w) == "d_three" and blocked_wait(b.start(w), w) is None
    nothing_open = replace(owing(w), ledger=())
    assert blocked_wait(nothing_open, w) is None


def friday() -> World:
    """Day one is a Friday whose afternoon cart brings the salt brew lacks; the next cart is a week on, day 8."""
    data: dict[str, Any] = s.content_data(((1, b.day_of(["d_three"])), (8, b.day_of(["s_one"]))), tea=0, salt=0)
    data["ingredients"][0]["from"] = [{"kind": "event", "event": "fri"}]
    data["sourcing"] = [{"id": "cart_salt", "name": "Salt", "from": {"kind": "event", "event": "fri"}, "hours": 1,
                         "brings": {"salt": 2}, "source": "draft"}]
    return World(b.calendar("2026-02-06"), content_from_data(data), b.cases())


@pytest.mark.xfail(strict=True, reason="#958: the wait skips today's afternoon cart")
def test_owed_work_short_of_this_afternoons_cart_is_offered_the_wait_to_this_afternoon() -> None:
    w = friday()
    state = owing(w)
    assert (state.day, state.slot, counter(state, w)) == (1, Slot.MORNING, None)
    offered = blocked_wait(state, w)
    assert offered is not None and offered.preview is not None
    assert (offered.id, offered.preview.arrives.day, offered.preview.slot) == ("fri", 1, Slot.AFTERNOON)
    after = apply(state, WaitFor("fri"), w)
    assert (after.day, after.slot) == (1, Slot.AFTERNOON) and offered.preview.days == ()


def test_broad_stock_with_nothing_on_the_ledger_offers_no_wait() -> None:
    w = world(tea=9)
    left = apply(b.start(w), Next(), w)  # d_three let go: open, owing nothing yet; the eel is held, salt comes Wednesday
    assert left.ledger and left.held("eel") == 1 and not left.wants
    assert blocked_wait(left, w) is None, "pickle takes the eel and Wednesday's salt, but nothing on the ledger needs it"
