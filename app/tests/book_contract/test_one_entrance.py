"""A first meeting plays one entrance (docs/decisions/presentation.md, "Lines carry the scene in full sentences, and every
name is introduced"): a line that brings someone in is marked `enters`, a first meeting whose beat opens on one skips the
arrival, and the simulator fails a first meeting that plays two."""
from dataclasses import replace

import pytest

from gotobeds_app.engine import ContentFormatError, World, line_from_data, new_game, scene_from_data
from gotobeds_app.engine.counter.visits import meet
from gotobeds_app.sim.showings import arrivals, cast_of, lines_of
from gotobeds_app.sim.violation import ARRIVAL
from tests.sim_contract.lib import library

ENTERING = ("nan_in_sitting", "nan_back_step_knees", "abner_maud_yesterday", "echo_hob_kit_talking", "wilf_eel_dare",
            "echo_wat_kit_renewal")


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


def test_the_skipped_arrival_never_comes_later() -> None:
    world = library().world()
    after = meet(new_game(1, world), world, "nan_in_sitting")
    ids = lines_of(world, "nan_in_for_linctus", after)[0]
    assert ids[0] == "nan_wants_linctus" and _entrances(world, ids) == []


def test_cobbs_first_meeting_plays_his_arrival_once() -> None:
    world = library().world()
    ids = lines_of(world, "cobb_introduced", new_game(1, world))[0]
    assert ids[:3] == ("cobb_intro_trap", "cobb_intro_name", "cobb_intro_door")
    assert _entrances(world, ids) == ["cobb_intro_trap"]


def test_a_first_meeting_with_a_second_entrance_is_caught() -> None:
    world = library().world()
    scenes = tuple(replace(s, lines=(*s.lines[:1], "nan_sits_first", *s.lines[1:])) if s.id == "cobb_introduced" else s
                   for s in world.content.scenes)
    planted = replace(world, content=replace(world.content, scenes=scenes))
    state = new_game(1, planted)
    found = [v.detail for v in arrivals(state, planted, "cobb_introduced", lines_of(planted, "cobb_introduced", state)[0])]
    assert found == ["day 1: cobb_introduced plays 2 entrances at a first meeting: cobb_intro_trap, nan_sits_first"]


def test_enters_is_a_bool_on_lines_only() -> None:
    line = {"id": "a", "speaker": "shop", "mood": "neutral", "source": "draft", "text": "Ebba comes in."}
    assert line_from_data({**line, "enters": True}).enters and not line_from_data(line).enters
    with pytest.raises(ContentFormatError) as e:
        line_from_data({**line, "enters": "yes"}, "lines[0]")
    assert (e.value.where, e.value.reason) == ("lines[0].enters", "bad_type")
    with pytest.raises(ContentFormatError) as e:
        scene_from_data({"id": "s", "cast": [], "lines": ["a"], "source": "draft", "enters": True}, "scenes[0]")
    assert (e.value.where, e.value.reason) == ("scenes[0].enters", "unknown_field")
