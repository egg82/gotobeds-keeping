"""The engine's `replace` (`engine/state.py`) copies a `State` field by field: the copy must be the state
`dataclasses.replace` builds, which holds only while a `State` carries nothing but its fields."""
import dataclasses

import pytest

from gotobeds_app.engine.day import Slot
from gotobeds_app.engine.state import State, replace
from tests.engine_contract.gen import SEEDS, play_live, random_commands


def _two_states() -> tuple[State, State]:
    run = play_live(SEEDS[0], random_commands(7, 40))
    return run.states[0], run.final


def test_a_state_holds_nothing_but_its_fields():
    state = _two_states()[1]
    assert list(vars(state)) == [f.name for f in dataclasses.fields(State)]
    assert not hasattr(State, "__post_init__")


@pytest.mark.parametrize("name", [f.name for f in dataclasses.fields(State)])
def test_each_field_replaced_is_the_state_dataclasses_builds(name: str):
    first, last = _two_states()
    changes = {name: getattr(last, name)}
    made, built = replace(first, **changes), dataclasses.replace(first, **changes)
    assert made == built and list(vars(made)) == list(vars(built)) and type(made) is State
    assert replace(first) == first and replace(first) is not first


@pytest.mark.parametrize("name", [f.name for f in dataclasses.fields(State) if f.type is int])
def test_a_number_changed_lands_and_nothing_else_moves(name: str):
    """The states above come from the engine, which makes them with `replace`, so they cannot catch a change it drops;
    these values come from outside it."""
    first = _two_states()[0]
    made = replace(first, **{name: getattr(first, name) + 1})
    assert getattr(made, name) == getattr(first, name) + 1
    assert made == dataclasses.replace(first, **{name: getattr(first, name) + 1}) != first


def test_an_unknown_field_is_refused_as_dataclasses_refuses_it():
    with pytest.raises(TypeError):
        replace(_two_states()[0], no_such_field=1)


def test_anything_but_a_state_goes_to_dataclasses():
    @dataclasses.dataclass(frozen=True)
    class Other:
        x: int
        slot: Slot

    assert replace(Other(1, Slot.MORNING), x=2) == Other(2, Slot.MORNING)
