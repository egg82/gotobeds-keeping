"""A daylight form displaces an ordinary customer (`engine/counter/customers.py`, `wanted`): a front slot that
places one draws one customer fewer than it writes, or than a story day's cap allows, whatever the form's kind, and never
fewer than none."""
from dataclasses import replace

from gotobeds_app.engine import Slot, World, coming, wanted
from gotobeds_app.services import shipped

SEED = 3


def _with_morning(beats: tuple[str, ...], customers: int, day: int = 15) -> tuple[World, int]:
    """The shipped world with `day`'s morning placing `beats` and writing `customers`: the world and the day. Day 15 is
    before the story days begin; day 37 is one."""
    lib = shipped()
    days = list(lib.content.days.played)
    i = next(i for i, d in enumerate(days) if d.day == day)
    days[i] = replace(days[i], beats={**days[i].beats, Slot.MORNING: beats}, customers={Slot.MORNING: customers})
    content = replace(lib.content, days=replace(lib.content.days, played=tuple(days)))
    return replace(lib.world(), content=content), day


def test_a_slot_that_places_a_form_draws_one_customer_fewer() -> None:
    plain, day = _with_morning(("bryony_friend_awake",), 3)
    formed, _ = _with_morning(("bryony_friend_awake", "wilf_bottle"), 3)
    assert len(coming(plain, SEED, day, Slot.MORNING)) == 3, "the control: no form, the written count"
    assert len(coming(formed, SEED, day, Slot.MORNING)) == 2
    played = formed.content.played_by_day[day]
    assert wanted(formed.content, played, Slot.MORNING) == 2


def test_on_a_story_day_the_form_comes_off_the_capped_count() -> None:
    capped, day = _with_morning(("josiah_fog_cough",), 3, 37)
    formed, _ = _with_morning(("josiah_fog_cough", "wilf_bottle"), 3, 37)
    assert wanted(capped.content, capped.content.played_by_day[day], Slot.MORNING) == 2, "the control: the story cap"
    assert wanted(formed.content, formed.content.played_by_day[day], Slot.MORNING) == 1


def test_a_slot_writing_no_customers_stays_at_none() -> None:
    formed, day = _with_morning(("wilf_bottle", "hob_bottle"), 1)
    assert wanted(formed.content, formed.content.played_by_day[day], Slot.MORNING) == 0
    assert coming(formed, SEED, day, Slot.MORNING) == ()
