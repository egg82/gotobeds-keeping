"""A first meeting plays one entrance (docs/decisions/presentation.md, "Lines carry the scene in full sentences, and every
name is introduced"): a line that brings someone in is marked `enters`, a first meeting whose beat opens on one skips the
arrival, and the simulator fails a first meeting that plays two."""
from dataclasses import replace

import pytest

from gotobeds_app.engine import World, new_game
from gotobeds_app.sim.showings import arrivals, cast_of, lines_of
from gotobeds_app.sim.violation import ARRIVAL
from tests.sim_contract.lib import library

ENTERING = ("nan_in_sitting", "echo_hob_kit_talking")
"""A visit and an echo that open on an entrance."""


def _entrances(world: World, ids: tuple[str, ...]) -> list[str]:
    return [x for x in ids if world.content.line_by_id[x].enters]


@pytest.mark.parametrize("beat", ENTERING)
def test_a_first_meeting_that_opens_on_an_entrance_plays_only_that_one(beat: str) -> None:
    world = library().world()
    ids = lines_of(world, beat, new_game(1, world))[0]
    (who,) = cast_of(world, beat)
    arrival = next(v.arrival for v in world.content.villagers if v.id == who)
    assert not set(arrival) & set(ids)
    assert _entrances(world, ids) == [ids[0]]
    assert [v for v in arrivals(new_game(1, world), world, beat, ids) if v.invariant == ARRIVAL] == []


def test_a_first_meeting_with_a_second_entrance_is_caught() -> None:
    world = library().world()
    scenes = tuple(replace(s, lines=(*s.lines[:1], "nan_sits_first", *s.lines[1:])) if s.id == "cobb_introduced" else s
                   for s in world.content.scenes)
    planted = replace(world, content=replace(world.content, scenes=scenes))
    state = new_game(1, planted)
    found = [v.detail for v in arrivals(state, planted, "cobb_introduced", lines_of(planted, "cobb_introduced", state)[0])]
    assert found == ["day 1: cobb_introduced plays 2 entrances at a first meeting: cobb_intro_trap, nan_sits_first"]
