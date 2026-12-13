"""A ring chosen to give way is not renewed (docs/decisions/workings.md, "A keeping slackens, then gives way"): serving a
reply whose `lapses` names a ring records the choice on that ring, the wall offers it no renewal, and `Renew` refuses it
`no_renewal`; the other rings of the choice renew as before."""
from dataclasses import replace
from functools import cache

from gotobeds_app import engine
from gotobeds_app.api.back_room_views import wall_view
from gotobeds_app.sim.skip import check_skip
from tests.content.test_wat_second_visit import WORLD, served
from tests.visits_contract.build import refusal


@cache
def served_alms_lapse() -> engine.State:
    """Day 40 with Wat's case served `alms_lapse`, as save 86 served it."""
    return served("alms_lapse")


def night_of(state: engine.State, day: int) -> engine.State:
    return replace(state, day=day, slot=engine.Slot.NIGHT, hours_left=engine.SLOT_HOURS[engine.Slot.NIGHT], beat=0)


def test_the_ring_a_served_reply_lets_give_way_is_marked_and_the_others_are_not() -> None:
    marked = {h.ring: h.let_lapse for h in served_alms_lapse().wall if h.ring.startswith("sedge")}
    assert marked == {"sedge_ferry": False, "sedge_alms": True, "sedge_girl": False}


def test_the_wall_offers_no_renewal_of_the_chosen_ring_and_renew_refuses_it() -> None:
    night = night_of(served_alms_lapse(), 46)
    listed = [r.ring for r in engine.renewals(night, WORLD)]
    assert "sedge_girl" in listed and "sedge_alms" not in listed
    assert refusal(night, engine.Renew("sedge_alms"), WORLD) == "no_renewal"
    [alms] = [r for r in wall_view(night, WORLD) if r.ring == "sedge_alms"]
    assert alms.let_lapse and alms.renewal is None and alms.holds_through is not None and alms.holds_through.day == 46
    renewed = engine.apply(night, engine.Renew("sedge_girl"), WORLD)
    assert next(h for h in renewed.wall if h.ring == "sedge_girl").due == 411


def test_the_chosen_ring_still_gives_way_on_its_own_day() -> None:
    after = engine.apply(night_of(served_alms_lapse(), 46), engine.EndSlot(), WORLD)
    assert ("sedge_alms", "lapsed") in after.released


def test_a_night_skips_over_the_ferrymans_ring_once_it_is_chosen_to_give_way_and_says_it_gives_way() -> None:
    night = night_of(served("ferry_lapse"), 40)
    preview, after = engine.preview_end_slot(night, WORLD), engine.apply(night, engine.EndSlot(), WORLD)
    assert after.day > 42 and ("sedge_ferry", "lapsed") in after.released
    assert engine.Due(42, "ring", "sedge_ferry") in preview.lapses
    assert check_skip(night, after, preview, WORLD) == []
