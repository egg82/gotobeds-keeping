"""Introducing the shop (`engine/counter/introduce.py`): the switch, the two commands, what is greyed, and that nothing
here spends time or makes another command refuse."""
from dataclasses import replace

import pytest

from gotobeds_app.engine import (EndSlot, Introduce, IntroduceShop, Make, Name, Next, Refused, Serve, Slot, State, apply, counter, from_wire, greyed,
                                 introduction_step, new_game, slot_done, to_wire)
from gotobeds_app.sim.players import every_command
from tests.sim_contract.lib import library

BAR = ["back_room", "grimoire", "calendar", "window", "end"]


def _named(introduce: bool) -> State:
    world = library().world()
    return apply(new_game(1, world), Name("Tester", "she", introduce), world)


def _morning_done(introduce: bool) -> State:
    """Day 1's morning after Bryony has gone, her tea set aside, and the morning's ordinary customer let go: the first
    quiet moment."""
    world = library().world()
    state = _named(introduce)
    for command in (Serve("bryony_gran_tired", "bryony_sleepless", "sleep_tea"), Make("sleep_tea", "bryony_gran_tired"), Next()):
        state = apply(state, command, world)
    while counter(state, world) is not None:
        state = apply(state, Next(), world)
    return state


def _step_id(state: State) -> str | None:
    now = introduction_step(state, library().world())
    return None if now is None else now.id


@pytest.mark.parametrize(("command", "wire"), [
    (Introduce("grimoire"), ("introduce", {"intro": "grimoire"})),
    (IntroduceShop(False), ("introduce_shop", {"on": False})),
    (Name("Tester", "she", True), ("name", {"name": "Tester", "gender": "she", "introduce": True})),
    (Name("Tester", "she"), ("name", {"name": "Tester", "gender": "she"})),
])
def test_each_command_goes_to_the_wire_and_back(command: object, wire: tuple[str, dict[str, object]]):
    assert to_wire(command) == wire  # pyright: ignore[reportArgumentType] -- each case is a Command
    assert from_wire(*wire) == command


def test_a_name_from_before_introductions_has_no_switch_of_its_own_and_bad_payloads_are_refused():
    assert from_wire("name", {"name": "Tester", "gender": "she"}) == Name("Tester", "she", None)
    bad: list[tuple[str, dict[str, object]]] = [("name", {"name": "T", "gender": "she", "introduce": "yes"}),
                                                ("introduce_shop", {"on": 1}), ("introduce", {"intro": 3})]
    for kind, payload in bad:
        with pytest.raises(Refused, match="bad_payload"):
            from_wire(kind, payload)


def test_a_save_named_before_introductions_has_the_switch_on_nothing_greyed_and_its_mechanics_steps_pending():
    world = library().world()
    state = apply(new_game(1, world), Name("Tester", "she"), world)
    assert (state.introducing, greyed(state, world)) == (True, ())
    for command in (Serve("bryony_gran_tired", "bryony_sleepless", "sleep_tea"), Make("sleep_tea", "bryony_gran_tired"), Next()):
        state = apply(state, command, world)
    while counter(state, world) is not None:
        state = apply(state, Next(), world)
    assert _step_id(state) == "wall_notes"
    with pytest.raises(Refused, match="already_introduced"):
        apply(state, Introduce("grimoire"), world)


def test_with_the_switch_off_nothing_is_greyed_and_no_step_comes():
    world = library().world()
    for state in (_named(False), _morning_done(False)):
        assert (greyed(state, world), introduction_step(state, world)) == ((), None)
    assert slot_done(_morning_done(False), world)


def test_with_it_on_the_bar_starts_greyed_and_need_beats_spacing_while_ahead_of_need_waits():
    """The first quiet moment: the wall's note (needed now) holds the slot; the slot passing, needed now too, comes
    though the moment is used; the grimoire, given ahead of need, waits for a moment no step has used."""
    world = library().world()
    assert [g.id for g in greyed(_named(True), world)] == BAR
    state = _morning_done(True)
    assert _step_id(state) == "wall_notes" and not slot_done(state, world)
    state = apply(state, Introduce("wall_notes"), world)
    assert _step_id(state) == "slot_passes" and slot_done(state, world)
    after = apply(state, Introduce("slot_passes"), world)
    assert (_step_id(after), slot_done(after, world)) == (None, True)
    assert _step_id(replace(after, introduced=tuple(i for i in after.introduced if i[0] != "slot_passes")
                            + (("slot_passes", 1, after.slot, False),))) is None, "the grimoire waits: the moment is used"


def test_a_greyed_control_tapped_early_uses_up_no_quiet_moment():
    world = library().world()
    state = apply(_morning_done(True), Introduce("calendar"), world)
    assert state.introduced[-1] == ("calendar", 1, state.slot, False) and _step_id(state) == "wall_notes"


def test_a_step_never_comes_while_someone_is_at_the_counter():
    world = library().world()
    assert introduction_step(_named(True), world) is None


def test_introducing_takes_no_time_and_is_refused_for_an_unknown_or_done_step():
    world = library().world()
    state = _morning_done(True)
    after = apply(state, Introduce("calendar"), world)
    assert (after.day, after.slot, after.hours_left, after.turn) == (state.day, state.slot, state.hours_left, state.turn + 1)
    assert after.introduced == (("calendar", 1, state.slot, False),)
    for intro, reason in (("nowhere", "unknown_intro"), ("calendar", "already_introduced")):
        with pytest.raises(Refused, match=reason):
            apply(after, Introduce(intro), world)
    with pytest.raises(Refused, match="unchanged"):
        apply(after, IntroduceShop(True), world)


def test_off_mid_run_ungreys_everything_and_on_again_brings_back_only_the_steps_not_done():
    world = library().world()
    state = apply(_morning_done(True), Introduce("grimoire"), world)
    off = apply(state, IntroduceShop(False), world)
    assert (greyed(off, world), introduction_step(off, world), slot_done(off, world)) == ((), None, True)
    on = apply(off, IntroduceShop(True), world)
    assert [g.id for g in greyed(on, world)] == [i for i in BAR if i != "grimoire"]
    assert _step_id(on) == "wall_notes"


def test_a_pending_step_never_makes_another_command_refuse():
    """Every command worth trying from the first quiet moment is accepted or refused exactly as with the switch off."""
    lib, world = library(), library().world()
    state = _morning_done(True)
    assert introduction_step(state, world) is not None

    def accepted(s: State) -> list[bool]:
        out: list[bool] = []
        for command in [*every_command(s, lib, world), Next(), EndSlot()]:
            try:
                apply(s, command, world)
                out.append(True)
            except Refused:
                out.append(False)
        return out

    assert accepted(state) == accepted(replace(state, introducing=False))


def test_a_thing_used_counts_as_introduced_in_every_save_and_never_as_shown():
    """Ending a done slot uses the slot passing (the mortar's case is the first days' test). It holds with the switch off
    too, so turning it on later never introduces what the save already did."""
    world = library().world()
    for introduce in (True, False):
        state = apply(_morning_done(introduce), EndSlot(), world)
        assert ("slot_passes", 1, Slot.MORNING, False) in state.introduced
        assert "grimoire" not in {i for i, *_ in state.introduced}
