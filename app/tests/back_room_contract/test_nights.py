"""A threading that owes more than one night ("about two nights", ruling on #87): each night is a whole working, paid and
listed, and only the last concludes the visit; the shop refuses it when too few nights are open before it falls due;
the content and simulator deadline checks count the nights it owes."""
from typing import Any

import pytest

from gotobeds_app.content.deadline_checks import can_act, nights_owed
from gotobeds_app.engine import (
    ContentFormatError, Refused, Serve, Slot, Thread, World, apply, content_from_data, keepings_paid, new_game, night_work,
)
from tests.back_room_contract.build import Case, Keeping, content_data
from tests.visits_contract.build import calendar, to_slot

RING = ("a", "b", "c")


def _data(nights: Any, field: str = "works") -> dict[str, Any]:
    data = content_data()
    reply = data["visits"][0]["on_outcome"]["o_renew" if field == "works" else "o_tea"]
    reply["nights"] = nights
    return data


def two_nights() -> World:
    return World(calendar(), content_from_data(_data(2)), {"case": Case()}, {"k": Keeping()})


def test_the_first_night_pays_and_leaves_one_owed_and_the_second_concludes() -> None:
    w = two_nights()
    owed = apply(new_game(1, w), Serve("v_pat", "c1", "renew"), w)
    assert owed.ledger[0].nights == 2 and night_work(owed, w)[0].nights == 2
    first = apply(to_slot(owed, w, 1, "night"), Thread("v_pat", RING), w)
    entry = next(o for o in first.ledger if o.visit == "v_pat")
    assert (entry.nights, keepings_paid(first), first.results) == (1, 1, ())
    assert night_work(first, w)[0].nights == 1
    second = apply(to_slot(first, w, 2, "night"), Thread("v_pat", RING), w)
    assert all(o.visit != "v_pat" for o in second.ledger)
    assert (keepings_paid(second), second.results[-1]) == (2, ("v_pat", "o_kept"))


def test_work_owing_more_nights_than_are_open_is_not_taken() -> None:
    w = two_nights()
    start = new_game(1, w)  # due day 3: nights 1, 2 and 3 are open
    assert apply(start, Serve("v_pat", "c1", "renew"), w).ledger[0].nights == 2
    four = World(w.calendar, content_from_data(_data(4)), w.cases, w.keepings)
    with pytest.raises(Refused) as refused:
        apply(start, Serve("v_pat", "c1", "renew"), four)
    assert refused.value.reason == "back_room_sealed"


@pytest.mark.parametrize(("nights", "field"), [(1, "works"), (0, "works"), (2, "hands_over")])
def test_nights_are_two_or_more_and_only_on_a_threading(nights: int, field: str) -> None:
    with pytest.raises(ContentFormatError):
        content_from_data(_data(nights, field))


def test_the_deadline_check_counts_the_nights_owed() -> None:
    cal = calendar()
    visit = content_from_data(_data(2)).visits[0]
    assert nights_owed(visit) == 2
    assert can_act(cal, (1, Slot.MORNING), 2, (Slot.NIGHT,), need=2)
    assert not can_act(cal, (1, Slot.NIGHT), 1, (Slot.NIGHT,), need=2)
    assert not can_act(cal, (1, Slot.MORNING), 3, (Slot.NIGHT,), lambda d, s: d != 2, need=2)
