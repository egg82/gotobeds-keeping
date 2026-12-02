"""Introducing the shop (`engine/counter/introduce.py`): the switch, the two commands, what is greyed, and that nothing
here spends time or makes another command refuse."""
from dataclasses import replace

import pytest

from gotobeds_app.engine import (EndSlot, Introduce, IntroduceShop, Make, Name, Next, Refused, Serve, State, apply, from_wire, greyed,
                                 introduction_step, new_game, slot_done, to_wire)
from gotobeds_app.sim.players import every_command
from tests.sim_contract.lib import library

BAR = ["back_room", "grimoire", "calendar", "window", "end"]


def _named(introduce: bool) -> State:
    world = library().world()
    return apply(new_game(1, world), Name("Tester", "she", introduce), world)


def _morning_done(introduce: bool) -> State:
    """Day 1's morning after Bryony has gone, her tea set aside: the first quiet moment."""
    world = library().world()
    state = _named(introduce)
    for command in (Serve("bryony_gran_tired", "bryony_sleepless", "sleep_tea"), Make("sleep_tea", "bryony_gran_tired"), Next()):
        state = apply(state, command, world)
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
    assert _step_id(state) == "slot_passes"
    with pytest.raises(Refused, match="already_introduced"):
        apply(state, Introduce("grimoire"), world)


def test_with_the_switch_off_nothing_is_greyed_and_no_step_comes():
    world = library().world()
    for state in (_named(False), _morning_done(False)):
        assert (greyed(state, world), introduction_step(state, world)) == ((), None)
    assert slot_done(_morning_done(False), world)


def test_with_it_on_the_bar_starts_greyed_and_a_quiet_moment_holds_one_step_the_pass_first():
    """The first quiet moment's step is the one for what the player must do now, the slot passing; once it has been on
    screen the slot holds no other, though the wall's note and the grimoire are waiting."""
    world = library().world()
    assert [g.id for g in greyed(_named(True), world)] == BAR
    state = _morning_done(True)
    assert _step_id(state) == "slot_passes" and slot_done(state, world)
    after = apply(state, Introduce("slot_passes"), world)
    assert (_step_id(after), slot_done(after, world)) == (None, True)
    assert _step_id(replace(after, introduced=())) == "slot_passes", "the slot is spent by the step shown, nothing else"


def test_a_greyed_control_tapped_early_uses_up_no_quiet_moment():
    world = library().world()
    state = apply(_morning_done(True), Introduce("calendar"), world)
    assert state.introduced[-1] == ("calendar", 1, state.slot, False) and _step_id(state) == "slot_passes"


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
    assert _step_id(on) == "slot_passes"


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
