"""A skip never breaks a promise (docs/decisions/days.md, "Every played day is worth playing"): on a day the story does
not fill, the herb bed holds the afternoon while what it brings would let something owed be made, and a wait that
would carry a promise past its due day is refused `owed_between`. In `build.py`'s world plus a recipe making the owed
tea from the bed's fern, `d_owe` is owed a tea on day 1, due day 7; the cart comes on days 2 and 9, and the next
played day is 12."""
from typing import Any

from gotobeds_app.engine import EndSlot, Make, Slot, Source, World, WaitFor, apply, content_from_data, preview_end_slot

from gotobeds_app.sim.landing import check_landing
from tests.source_contract import build as sb
from tests.visits_contract import build as vb

BREW: dict[str, Any] = {"id": "brew", "inputs": {"fern": 1}, "hours": [2, 1], "makes": "tea",
                        "known_from": {"day": 1, "slot": "morning"}, "source": "draft"}


def world(due_in_days: int = 6, first: tuple[str, ...] = ("d_owe",), twelfth: tuple[str, ...] = ()) -> World:
    data = sb.content_data(played=((1, vb.day_of(list(first))), (12, vb.day_of(list(twelfth)))))
    data["recipes"] = [BREW]
    data["visits"] = [{**sb.D_OWE, "due_in_days": due_in_days}]
    return World(vb.calendar(), content_from_data(data), vb.cases())


def test_an_empty_morning_goes_on_to_the_afternoon_the_herb_bed_makes_the_owed_tea_in() -> None:
    w = world()
    day3 = sb.until(sb.owe(w), w, 3)
    assert day3.held("fern") == 0 and day3.ledger
    afternoon = apply(day3, EndSlot(), w)
    assert (afternoon.day, afternoon.slot) == (3, Slot.AFTERNOON)
    assert check_landing(afternoon, w) == [], "the simulator's own read: the afternoon has the herb bed to offer"
    made = apply(apply(afternoon, Source("bed"), w), Make("brew", aside="d_owe"), w)
    assert [o.set_aside for o in made.ledger] == [True]


def test_the_due_days_afternoon_is_held_and_its_end_names_the_lapse() -> None:
    w = world()
    due = sb.until(sb.owe(w), w, 7)
    afternoon = apply(due, EndSlot(), w)
    assert (afternoon.day, afternoon.slot) == (7, Slot.AFTERNOON)
    assert [(d.ref, d.day) for d in preview_end_slot(afternoon, w).lapses] == [("d_owe", 7)]


def test_control_with_nothing_owed_the_skip_is_unchanged() -> None:
    w = world(first=(), twelfth=("d_owe",))
    landed = apply(vb.place(w, 1, "morning"), EndSlot(), w)
    assert (landed.day, landed.slot) == (12, Slot.MORNING)


def test_a_wait_past_the_promises_due_day_is_refused() -> None:
    w = world()
    day3 = sb.until(sb.owe(w), w, 3)
    sb.refuses(day3, WaitFor("tue"), w, "owed_between")


def test_control_with_the_promise_due_after_the_arrival_the_same_wait_lands() -> None:
    w = world(due_in_days=10)
    assert apply(sb.until(sb.owe(w), w, 3), WaitFor("tue"), w).day == 9
