"""Hob's collie, the first fen calling as shipped (#195): on day 163, once Wat's offer has taught the calling back, Hob
asks for Moss back from the fen, and Bryony stops by that afternoon so the sundew the bottle needs can be asked of her;
the bottle teaches the sundew, sealing it hangs Moss's ring, and turning Hob down is echoed on day 176. Each test starts
from a state on the day it needs."""
from dataclasses import replace

from gotobeds_app.services import shipped
from gotobeds_app.engine import (
    SLOT_HOURS, CallBack, Choose, Decline, Make, Next, Refused, Slot, Source, State, apply, counter, schedule,
)
from gotobeds_app.minigames import bottle

from tests.content.customers.story_world import story_world

LIB = shipped()
WORLD = story_world(LIB)
DAYS = {b: d.day for d in LIB.content.days.played for beats in d.beats.values() for b in beats}
BOTTLE = ("sundew", "ditch", "honey")


def at(day: int, slot: Slot = Slot.MORNING, **fields: object) -> State:
    return replace(State(seed=1, day=day, slot=slot, hours_left=SLOT_HOURS[slot], turn=0), **fields)


def taught(result: str = "browband_called", slot: Slot = Slot.MORNING, **fields: object) -> State:
    return at(163, slot, results=(("wat_teaches_calling", result),), **fields)


def test_hob_and_bryony_come_on_day_163_only_once_wats_offer_taught_the_calling() -> None:
    assert (DAYS["hob_moss"], DAYS["bryony_reed_cuts"], DAYS["echo_hob_moss"]) == (163, 163, 177)
    def afternoon(result: str) -> str | None:
        return counter(taught(result, Slot.AFTERNOON), WORLD)
    for result in ("browband_called",):
        assert (counter(taught(result), WORLD), afternoon(result)) == ("hob_moss", "bryony_reed_cuts")
    for result in ("none", "declined", "unmet"):
        assert (counter(taught(result), WORLD), afternoon(result)) == (None, None), result


def test_the_calendar_shows_bryonys_valerian_on_day_163_only_on_a_save_she_comes_to() -> None:
    for result, comes in (("browband_called", True), ("none", False), ("declined", False)):
        [day] = [d for d in schedule(at(161, results=(("wat_teaches_calling", result),)), WORLD).certain if d.day == 163]
        shown = [(a.ref, a.ingredients) for a in day.arrivals if a.by == "visit"]
        assert (shown == [("bryony_reed_cuts", ("valerian",))], "bryony" in day.expected) == (comes, comes), result


def test_the_bottle_teaches_the_sundew_under_a_call_into_the_fen() -> None:
    case = LIB.callings["hob_moss"].case
    assert case.guide is not None and bottle.is_teach(case.guide) and [s.act for s in case.guide.steps] == [bottle.Add("sundew")]
    assert case.subject("moss").fen and bottle.winners(case) == (BOTTLE,)


def test_a_shop_with_no_sundew_or_sleep_tea_gets_both_from_bryony_and_seals_hobs_bottle() -> None:
    state = apply(taught(made=(("sleep_tea", 1),)), Choose("hob_moss", "hob_moss_owed"), WORLD)
    assert [(o.calls, o.due) for o in state.ledger] == [("hob_moss", 167)]
    state = replace(state, slot=Slot.AFTERNOON, hours_left=SLOT_HOURS[Slot.AFTERNOON], beat=0)
    assert counter(state, WORLD) == "bryony_reed_cuts" and state.held("valerian") == 0
    for command in (Source("herb_bed"), Make("sleep_tea"), Source("bryony_sundew")):
        state = apply(state, command, WORLD)
    assert [(c.day, c.sourcing) for c in state.coming] == [(165, "bryony_sundew")]
    night = replace(state, day=164, slot=Slot.NIGHT, hours_left=SLOT_HOURS[Slot.NIGHT], coming=(), stock=(("sundew", 1),))
    state = apply(night, CallBack("hob_moss", BOTTLE), WORLD)
    [moss] = [h for h in state.wall if h.ring == "moss"]
    assert moss.due is None and moss.called == ("hob_moss", 164) and state.held("sundew") == 0
    assert dict(state.results)["hob_moss"] == "moss_called" and not state.ledger


def test_without_the_sundew_the_bottle_is_refused_before_anything_is_paid() -> None:
    owed = apply(taught(), Choose("hob_moss", "hob_moss_owed"), WORLD)
    night = replace(owed, slot=Slot.NIGHT, hours_left=SLOT_HOURS[Slot.NIGHT])
    try:
        apply(night, CallBack("hob_moss", BOTTLE), WORLD)
    except Refused as refused:
        assert refused.reason == "not_in_stock"
    else:
        raise AssertionError("sealed without sundew")


def beats_at_counter(state: State) -> list[str]:
    out: list[str] = []
    while (beat := counter(state, WORLD)) is not None:
        out.append(beat)
        state = apply(state, Next(), WORLD)
    return out


def test_turning_hob_down_is_echoed_on_day_177() -> None:
    declined = apply(taught(), Decline("hob_moss"), WORLD)
    assert dict(declined.results)["hob_moss"] == "declined"
    assert "echo_hob_moss" in beats_at_counter(at(177, results=declined.results))
    assert "echo_hob_moss" not in beats_at_counter(at(177, results=(("hob_moss", "moss_called"),)))
