"""`applied` (`sim/players/applied.py`) answers a command asked again of the same state from its last answer, and only then."""
from dataclasses import replace

import pytest

from gotobeds_app.engine import Command, EndSlot, Next, Refused, Slot, State, World, apply, new_game
from gotobeds_app.sim.players import applied as module
from gotobeds_app.sim.players.applied import applied, forget

from tests.sim_contract.lib import library

WORLD = library().world()
STATE = replace(new_game(1, WORLD), day=33, slot=Slot.AFTERNOON)


@pytest.fixture(autouse=True)
def _forget() -> None:
    forget()


def _counting(monkeypatch: pytest.MonkeyPatch) -> list[Command]:
    calls: list[Command] = []

    def counted(state: State, command: Command, world: World) -> State:
        calls.append(command)
        return apply(state, command, world)

    monkeypatch.setattr(module, "apply", counted)
    return calls


def test_the_same_state_and_command_are_applied_once(monkeypatch: pytest.MonkeyPatch) -> None:
    calls = _counting(monkeypatch)
    first = applied(STATE, EndSlot(), WORLD)
    assert applied(STATE, EndSlot(), WORLD) is first and calls == [EndSlot()]
    assert first == apply(STATE, EndSlot(), WORLD)


def test_another_command_or_another_state_is_applied_afresh(monkeypatch: pytest.MonkeyPatch) -> None:
    calls = _counting(monkeypatch)
    applied(STATE, EndSlot(), WORLD)
    applied(STATE, Next(), WORLD)
    applied(replace(STATE, hours_left=1), EndSlot(), WORLD)
    assert len(calls) == 3


def test_a_refusal_is_asked_once_and_raised_each_time(monkeypatch: pytest.MonkeyPatch) -> None:
    calls = _counting(monkeypatch)
    empty = apply(apply(STATE, Next(), WORLD), Next(), WORLD)
    refusals: list[str] = []
    for _ in range(2):
        with pytest.raises(Refused) as raised:
            applied(empty, Next(), WORLD)
        refusals.append(raised.value.reason)
    assert len(calls) == 1 and refusals[0] == refusals[1]
