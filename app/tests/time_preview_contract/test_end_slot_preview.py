"""Ending a slot is exactly its preview: over seeded play, what `apply(EndSlot)` does is what `preview_end_slot` said."""
import dataclasses

import pytest

from gotobeds_app.engine import SLOT_HOURS, EndSlot, Next, Open, State, World, apply, counter, preview_end_slot

from tests.time_preview_contract.states import played, worlds
from tests.visits_contract import build as b

SEEN: dict[str, int] = {}


def tally(what: str) -> None:
    SEEN[what] = SEEN.get(what, 0) + 1


def check(state: State, world: World) -> None:
    before = dataclasses.replace(state)
    preview = preview_end_slot(state, world)
    assert state == before
    after = apply(state, EndSlot(), world)
    assert (after.slot, after.day) == (preview.next_slot, preview.arrives.day)
    assert preview.arrives == world.calendar.facts(after.day)
    closed = after.slot in preview.arrives.closed
    assert (after.hours_left, after.beat) == (0 if closed else SLOT_HOURS[after.slot], 0)
    assert preview.hours_unspent == state.hours_left
    opened = [Open(a.beat, a.due) for a in preview.ahead if a.effect == "commission" and a.due is not None]
    assert all((a.due is not None) == (a.effect == "commission") for a in preview.ahead)
    lapsed = [d.ref for d in preview.lapses]
    assert all(d.kind == "commission" and d.day < after.day for d in preview.lapses)
    assert list(after.ledger) == [o for o in (*state.ledger, *opened) if o.visit not in lapsed]
    recorded = [(a.beat, "left" if a.effect == "leaves" else "seen") for a in preview.ahead if a.effect != "commission"]
    assert list(after.results[len(state.results):]) == [*recorded, *((v, "none") for v in lapsed)]
    assert (state.slot.value == "night") == (after.day > state.day) and (preview.lapses == () or after.day > state.day)
    tally("beats" if preview.ahead else "empty")
    tally("lapse" if preview.lapses else "nolapse")
    tally("closed" if closed else "open")
    for a in preview.ahead:
        tally(a.effect)


@pytest.mark.parametrize("seed", range(30))
def test_apply_end_slot_is_what_the_preview_said(seed: int) -> None:
    for w in worlds():
        for state in played(seed, w, 60):
            check(state, w)


def test_the_generated_states_meet_every_effect_a_lapse_and_a_closed_slot() -> None:
    for seed in range(30):
        for w in worlds():
            for state in played(seed, w, 60):
                check(state, w)
    assert SEEN["lapse"] > 5 and SEEN["closed"] > 5 and SEEN["empty"] > 5 and SEEN["nolapse"] > 50
    assert min(SEEN["commission"], SEEN["leaves"], SEEN["unseen"]) > 5


def test_the_standard_morning_names_each_beat_and_its_due_day() -> None:
    w = b.standard()
    preview = preview_end_slot(b.start(w), w)
    assert [(a.beat, a.kind, a.effect, a.due) for a in preview.ahead] == [
        ("d_three", "diagnosis", "commission", 4), ("s_one", "scene", "unseen", None),
        ("t_one", "trade", "leaves", None), ("d_free", "diagnosis", "leaves", None)]
    assert (preview.hours_unspent, preview.next_slot.value, preview.arrives.day, preview.lapses) == (4, "afternoon", 1, ())


def test_a_beat_already_behind_is_not_ahead() -> None:
    w = b.standard()
    state = apply(b.start(w), Next(), w)
    assert counter(state, w) == "s_one"
    assert [a.beat for a in preview_end_slot(state, w).ahead] == ["s_one", "t_one", "d_free"]


def test_the_night_says_what_lapses_as_the_day_turns() -> None:
    w = b.standard()
    assert [(d.day, d.ref) for d in preview_end_slot(b.to_slot(b.start(w), w, 4, "night"), w).lapses] == [(4, "d_three")]
    assert preview_end_slot(b.to_slot(b.start(w), w, 1, "night"), w).lapses == ()
