"""The shop's introductions come in time (`sim/branches/introduced.py`): the shipped steps pass on the first days, and the
check goes red on a step placed after its need and on a state whose only way forward is greyed."""
from dataclasses import replace

import pytest

from gotobeds_app.content import Library
from gotobeds_app.engine import State, World
from gotobeds_app.sim.branches import check_introductions
from gotobeds_app.sim.branches import introduced
from gotobeds_app.sim.violation import INTRO_GREYED, INTRO_LATE
from tests.sim_contract.lib import library

SHORT = 5
"""Days enough for the want and the first days' controls, inside a pull request's per-test budget."""


def _moved(lib: Library, step: str, when: str) -> Library:
    steps = tuple(replace(s, when=when) if s.id == step else s for s in lib.content.introductions)
    return replace(lib, content=replace(lib.content, introductions=steps))


def _never(state: State, world: World) -> bool:
    return False


def test_every_step_has_a_need_rule_and_every_rule_a_step():
    assert set(introduced.NEEDS) == {s.id for s in library().content.introductions}


def test_the_shipped_steps_come_before_what_needs_them_on_the_first_days():
    assert check_introductions(library(), 1, SHORT) == ()


def _new(lib: Library) -> list[str]:
    """The violations a planted list adds to the shipped one's, each as player and detail."""
    shipped = {(f.player, f.violation.detail) for f in check_introductions(library(), 1, SHORT)}
    return sorted(f"{f.player}: {f.violation.detail}" for f in check_introductions(lib, 1, SHORT)
                  if (f.player, f.violation.detail) not in shipped and f.violation.invariant == INTRO_LATE)


def test_a_step_placed_after_its_need_turns_it_red():
    """The want's step waiting for a night that is short of hours never comes, and the want is made all the same."""
    assert _new(_moved(library(), "make_want", "night_short")) == [
        f"introduced_{p}: make_want needed on day 4 morning before it was introduced" for p in ("diligent", "obliging")]


def test_a_control_promised_on_days_one_and_two_that_comes_later_turns_it_red():
    assert _new(_moved(library(), "grimoire", "night_work")) == [
        f"introduced_{p}: grimoire needed on day 2 night before it was introduced" for p in ("diligent", "obliging")]


def test_a_state_whose_only_way_forward_is_greyed_turns_it_red(monkeypatch: pytest.MonkeyPatch):
    """End's step never comes and no slot closes on Go on: a quiet slot then has only the greyed End."""
    monkeypatch.setattr(introduced, "slot_done", _never)
    lib = _moved(library(), "end", "night_short")
    found = check_introductions(replace(lib, content=replace(lib.content, introductions=tuple(
        s for s in lib.content.introductions if s.id != "slot_passes"))), 1, 2)
    greyed = [f.violation.detail for f in found if f.violation.invariant == INTRO_GREYED]
    assert greyed and all(d.endswith("greyed: end_slot") for d in greyed)
