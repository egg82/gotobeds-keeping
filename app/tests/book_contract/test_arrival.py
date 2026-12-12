"""A first meeting opens on the villager's arrival, in their own voice (`sim/showings.py`), and every entry a meeting or
a beat shown writes is written in some policy's run (`sim/story/history.py`): each check passes on the shipped content
and fails on a planted case."""
from dataclasses import replace

from gotobeds_app.engine import World, new_game
from gotobeds_app.sim import Readout, Run, play
from gotobeds_app.sim.showings import HELD_SECOND_ENTRANCE, Showings, arrivals, cast_of, lines_of
from gotobeds_app.sim.story.history import check_history, shown_entries
from gotobeds_app.sim.violation import ARRIVAL
from tests.sim_contract.lib import day_one_world, library


def _bryony(world: World, arrival: tuple[str, ...]) -> World:
    villagers = tuple(replace(v, arrival=arrival) if v.id == "bryony" else v for v in world.content.villagers)
    return replace(world, content=replace(world.content, villagers=villagers))


def _first_showing(world: World) -> list[str]:
    return [v.detail for v in Showings().record(new_game(1, world), world) if v.invariant == ARRIVAL]


def test_the_first_morning_opens_on_bryonys_arrival() -> None:
    assert _first_showing(day_one_world()) == []


def test_a_first_meeting_with_no_arrival_is_caught() -> None:
    assert _first_showing(_bryony(day_one_world(), ())) == ["day 1: bryony first met at bryony_gran_tired with no arrival"]


def test_an_arrival_with_no_line_in_their_own_voice_is_caught() -> None:
    assert _first_showing(_bryony(day_one_world(), ("bryony_arrives",))) == [
        "day 1: bryony's arrival at bryony_gran_tired has no line of theirs"]


def _entrances(world: World, beat: str) -> list[str]:
    state = new_game(1, world)
    return [v.detail for v in arrivals(state, world, beat, lines_of(world, beat, state)[0]) if "second entrance" in v.detail]


def test_cobbs_first_meeting_plays_one_entrance() -> None:
    assert _entrances(library().world(), "cobb_introduced") == []


def test_a_beat_that_opens_on_narration_after_the_arrival_is_a_second_entrance() -> None:
    world = library().world()
    scenes = tuple(replace(s, lines=("cobb_intro_trap", *s.lines)) if s.id == "cobb_introduced" else s for s in world.content.scenes)
    planted = replace(world, content=replace(world.content, scenes=scenes))
    assert _entrances(planted, "cobb_introduced") == [
        "day 1: cobb_introduced opens on a second entrance, cobb_intro_trap, after the arrival"]


def _own_first(world: World, beat: str) -> str:
    """The first line of `beat` after its cast's arrivals, with nobody met."""
    arrival = sum(len(v.arrival) for v in world.content.villagers if v.id in cast_of(world, beat))
    return lines_of(world, beat, new_game(1, world))[0][arrival]


def test_every_held_second_entrance_still_opens_on_narration() -> None:
    world = library().world()
    assert {b for b in HELD_SECOND_ENTRANCE if world.content.line_by_id[_own_first(world, b)].speaker == "shop"} == HELD_SECOND_ENTRANCE


def test_a_seeded_run_meets_everyone_with_an_arrival() -> None:
    run = play(library(), 1, "diligent", 12)
    assert [f.violation for f in run.failures if f.violation.invariant == ARRIVAL] == []


def test_an_entry_no_run_writes_is_caught_and_a_written_one_is_not() -> None:
    world = library().world()
    entries = shown_entries(world)
    assert "tom_bryony_no" in entries and "wilf_bets" in entries  # the two this case writes and leaves out
    state = replace(new_game(1, world), learned=(("wilf_bets", 1),))
    run = Run(1, "p", 3, state, (), (), Readout(), 0)
    missed = [f.violation.detail for f in check_history(world, [run])]
    assert "tom_bryony_no was written in no run" in missed and "wilf_bets was written in no run" not in missed
    assert len(missed) == len(entries) - 1
