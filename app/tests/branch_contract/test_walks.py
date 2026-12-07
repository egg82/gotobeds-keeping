"""A branch run never takes the working that walks the shopkeeper into the marsh, so a late beat can still come; a run
that means to walk still takes it. The player the steered one wraps is stubbed to ask for a renewal."""
import random

import pytest

from gotobeds_app.engine import Command, EndSlot, Renew, Slot, State, takes_last_years
from gotobeds_app.sim.branches import steer
from tests.sim_contract.lib import library

RENEW = Renew("kit")


def _state(keepings: int) -> State:
    """Night of day 240 with `keepings` keepings paid: seven bring the years to 42, and the eighth costs ten more."""
    workings = tuple((day, "keeping") for day in range(1, keepings + 1))
    return State(seed=0, day=240, slot=Slot.NIGHT, hours_left=0, turn=0, workings=workings)


def _asks_to_renew(*_args: object, **_kw: object) -> Command:
    return RENEW


def _play(monkeypatch: pytest.MonkeyPatch, state: State, walks: bool) -> Command:
    monkeypatch.setattr(steer, "working_player", _asks_to_renew)
    lib = library()
    return steer.steered((), walks=walks)(state, lib, lib.world(), random.Random(0))


def test_a_working_that_takes_the_last_years_is_left_to_a_branch_run_and_taken_by_one_that_walks(monkeypatch: pytest.MonkeyPatch) -> None:
    last = _state(7)
    assert takes_last_years(last, library().world())
    assert _play(monkeypatch, last, walks=False) == EndSlot()
    assert _play(monkeypatch, last, walks=True) == RENEW


def test_a_branch_run_still_takes_a_working_that_leaves_years_to_spare(monkeypatch: pytest.MonkeyPatch) -> None:
    spare = _state(2)
    assert not takes_last_years(spare, library().world())
    assert _play(monkeypatch, spare, walks=False) == RENEW
