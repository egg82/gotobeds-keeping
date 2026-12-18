"""A scene that collects (Nan's day-33 linctus, #1100) takes the jar only when it is the beat at the counter as the slot
ends, never from behind another beat (docs/decisions/counter.md, "A scene may collect through the same hand-over"), and
the End preview lists the hand-over in its words for a collection (#1152)."""
from dataclasses import replace

import pytest

from gotobeds_app.api.views.end_slot import end_slot_view
from gotobeds_app.engine import EndSlot, Slot, apply, counter, new_game
from gotobeds_app.services import shipped

LIB = shipped()
WORLD = LIB.world()
FRONT = "sleep_tea_label"
"""A scene with no `when`, put ahead of Nan's on day 33 afternoon."""


def _world(front: bool):
    if not front:
        return WORLD
    days = WORLD.content.days
    day = next(d for d in days.played if d.day == 33)
    beats = {**day.beats, Slot.AFTERNOON: (FRONT, *day.beats[Slot.AFTERNOON])}
    played = tuple(replace(d, beats=beats) if d.day == 33 else d for d in days.played)
    return replace(WORLD, content=replace(WORLD.content, days=replace(days, played=played)))


def _before(world, held: int):
    return replace(new_game(1, world), day=33, slot=Slot.AFTERNOON, stock=(("linctus", held),) if held else ())


@pytest.mark.parametrize("front, handed", [
    pytest.param(False, True, id="at_the_counter"),
    pytest.param(True, False, marks=pytest.mark.xfail(strict=True, reason="#1152: a scene behind another beat collects"), id="behind"),
])
def test_ending_the_slot_hands_the_jar_over_only_from_the_counter(front: bool, handed: bool) -> None:
    world = _world(front)
    before = _before(world, 1)
    assert counter(before, world) == (FRONT if front else "nan_in_sitting")
    after = apply(before, EndSlot(), world)
    assert (("nan_in_sitting", "handed") in after.results, after.held("linctus")) == (handed, 0 if handed else 1)
    assert ("nan_in_sitting", "seen") in after.results


@pytest.mark.parametrize("held, listed", [
    pytest.param(1, True, marks=pytest.mark.xfail(strict=True, reason="#1152: the preview hides the jar"), id="held"),
    pytest.param(0, False, id="none_held"),
])
def test_the_end_preview_lists_the_jar_nan_collects_when_one_is_held(held: int, listed: bool) -> None:
    ahead = end_slot_view(_before(WORLD, held), WORLD).ahead
    assert [a.beat for a in ahead][:1] == ["nan_in_sitting"]
    assert [r.id for r in ahead[0].takes] == (["linctus"] if listed else [])
