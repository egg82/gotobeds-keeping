"""A save named before introductions (no "introduce" on its `name`) plays on with the switch on, its bar controls
introduced and its mechanics' steps pending, and no logged command does anything different for them: the tester's save
6 replays to the same state in every field as it does with no introductions in content at all, the vignettes'
draws included (an `EndSlot` from a slot with a step pending draws as it did)."""
import json
from dataclasses import fields, replace
from pathlib import Path

from gotobeds_app import engine
from tests.sim_contract.lib import library

SAVE = json.loads((Path(__file__).parents[1] / "playtest_contract" / "save6.json").read_text())
INTRO_FIELDS = {"introducing", "bar_introduced", "introduced"}


def _replayed(world: engine.World) -> list[engine.State]:
    state, out = engine.new_game(SAVE["seed"], world), list[engine.State]()
    for c in SAVE["commands"]:
        state = engine.apply(state, engine.from_wire(c["kind"], dict(c["payload"])), world)
        out.append(state)
    return out


def test_save_six_replays_every_field_as_it_would_with_no_introductions():
    world = library().world()
    bare = engine.World(world.calendar, replace(world.content, introductions=()), world.cases)
    pending = [engine.introduction_step(s, world) for s in _replayed(world)]
    assert any(p is not None for p in pending), "her save meets a pending step, so the comparison can fail"
    keep = [f.name for f in fields(engine.State) if f.name not in INTRO_FIELDS]
    for ours, theirs in zip(_replayed(world), _replayed(bare), strict=True):
        assert {k: getattr(ours, k) for k in keep} == {k: getattr(theirs, k) for k in keep}


def test_her_save_has_the_switch_on_and_nothing_greyed():
    last = _replayed(library().world())[-1]
    assert (last.introducing, last.bar_introduced, engine.greyed(last, library().world())) == (True, True, ())


def test_ending_a_slot_with_a_step_pending_draws_its_vignette_as_with_no_introductions():
    """An old save's first afternoon, after Bryony has called back for her tea, with the shelves' step pending (it holds
    the slot): ending the afternoon counts the vignette's draws exactly as a world with no introductions does."""
    world = library().world()
    bare = engine.World(world.calendar, replace(world.content, introductions=()), world.cases)
    log = [engine.Name("Tester", "she"), engine.Serve("bryony_gran_tired", "bryony_sleepless", "sleep_tea"),
           engine.Make("sleep_tea", "bryony_gran_tired"), engine.Next(), engine.Introduce("slot_passes"), engine.EndSlot(),
           engine.Next()]
    ours = engine.replay(1, log, world)
    theirs = engine.replay(1, [c for c in log if not isinstance(c, engine.Introduce)], bare)
    step = engine.introduction_step(ours, world)
    assert step is not None and step.when != "slot_passes" and not engine.slot_done(ours, world)
    assert engine.apply(ours, engine.EndSlot(), world).draws == engine.apply(theirs, engine.EndSlot(), bare).draws


def test_her_day_two_night_shows_the_mortars_daytime_step_and_what_she_used_counts_as_introduced():
    """Her hand-over used the wall's notes and her end of a done slot used the slot passing, so neither waits for her;
    the mortar's daytime step does, at her second night, since she never made the eels."""
    world = library().world()
    states = _replayed(world)
    last = states[-1]
    assert (last.day, last.slot) == (2, engine.Slot.NIGHT)
    step = engine.introduction_step(last, world)
    assert step is not None and step.id == "make_by_day"
    assert {i for i, _, _, shown in last.introduced if not shown} == {"wall_notes", "slot_passes"}
