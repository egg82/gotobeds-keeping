"""Which promise of a visit lapsed (`engine/standing/lapsed.py`) is read from what the save already holds: a diagnosis
from the serve it recorded, an ask from its one pick that owes work or, where picks differ only in who asked, from the
asking; a diagnosis opened and never served made no promise."""
from dataclasses import replace

import pytest

from gotobeds_app.engine import State, Slot, When, holds
from gotobeds_app.engine.standing.lapsed import lapsed_promise
from gotobeds_app.services import shipped

BASE = State(seed=0, day=20, slot=Slot.MORNING, hours_left=4, turn=0)
RENEWED = ("wat_kit_renewal", "keeping_slack", "renew")


def _on(visit: str, outcome: str) -> When:
    return When(None, (outcome,), lapsed=(visit,))


def test_a_diagnosis_served_with_a_promise_that_lapsed_names_that_promise() -> None:
    world = shipped().world()
    state = replace(BASE, results=(("wat_kit_renewal", "none"),), diagnosed=(RENEWED,))
    assert lapsed_promise(state, world, "wat_kit_renewal") == "wat_renew"
    assert holds(state, world, _on("wat_kit_renewal", "wat_renew")) and not holds(state, world, _on("wat_kit_renewal", "never"))


def test_a_diagnosis_opened_and_never_served_made_no_promise() -> None:
    world = shipped().world()
    state = replace(BASE, results=(("wat_kit_renewal", "none"),))
    assert lapsed_promise(state, world, "wat_kit_renewal") is None
    assert holds(state, world, _on("wat_kit_renewal", "never")) and not holds(state, world, _on("wat_kit_renewal", "wat_renew"))


def test_a_promise_kept_did_not_lapse() -> None:
    world = shipped().world()
    state = replace(BASE, results=(("wat_kit_renewal", "wat_renew"),), diagnosed=(RENEWED,))
    assert lapsed_promise(state, world, "wat_kit_renewal") is None


def test_an_ask_with_one_pick_that_owes_work_names_it() -> None:
    world = shipped().world()
    assert lapsed_promise(replace(BASE, results=(("hob_forget", "none"),)), world, "hob_forget") == "hob_forget_owed"
    assert lapsed_promise(replace(BASE, results=(("hob_forget", "declined"),)), world, "hob_forget") is None


@pytest.mark.parametrize("asker,outcome", [("bryony", "bryony_asked"), ("shop", "you_asked")])
def test_grans_two_asks_are_told_apart_by_who_asked(asker: str, outcome: str) -> None:
    world = shipped().world()
    state = replace(BASE, results=(("bryony_keep_gran", "none"),), asked=(("gran", asker),))
    assert lapsed_promise(state, world, "bryony_keep_gran") == outcome
    other = "you_asked" if outcome == "bryony_asked" else "bryony_asked"
    assert holds(state, world, _on("bryony_keep_gran", outcome)) and not holds(state, world, _on("bryony_keep_gran", other))


def test_one_lapse_among_several_visits_is_enough_and_never_needs_none() -> None:
    world = shipped().world()
    state = replace(BASE, results=(("hob_forget", "none"), ("ivy_forget", "ivy_forget_owed")))
    both = When(None, ("hob_forget_owed", "ivy_forget_owed"), lapsed=("hob_forget", "ivy_forget"))
    never = When(None, ("never",), lapsed=("hob_forget", "ivy_forget"))
    assert holds(state, world, both) and not holds(state, world, never)
