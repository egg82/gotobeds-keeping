"""The shop's introductions come in time (`sim/branches/introduced.py`): the shipped steps pass on the first days, and the
check goes red on a step placed after its need and on a state whose only way forward is greyed."""
import importlib
from dataclasses import replace

import pytest

from gotobeds_app.content import Library
from gotobeds_app.engine import State, World
from gotobeds_app.sim.branches import check_introductions
from gotobeds_app.sim.branches import introduced

introduce_module = importlib.import_module("gotobeds_app.engine.counter.introduce")
from gotobeds_app.sim.violation import INTRO_GREYED, INTRO_LATE
from tests.sim_contract.lib import library

SEEDS = 20
"""The seeds the sim plays (`sim/main.py`, `--seeds`)."""
SHORT = 5
"""Days enough for the want and the first days' controls, inside a pull request's per-test budget."""


def _moved(lib: Library, step: str, when: str) -> Library:
    steps = tuple(replace(s, when=when) if s.id == step else s for s in lib.content.introductions)
    return replace(lib, content=replace(lib.content, introductions=steps))


def _never(state: State, world: World) -> bool:
    return False


def test_every_step_has_a_need_rule_and_every_rule_a_step():
    assert set(introduced.NEEDS) == {s.id for s in library().content.introductions}


@pytest.mark.parametrize("seed", range(1, SEEDS + 1))
def test_the_shipped_steps_come_before_what_needs_them_on_the_first_days(seed: int):
    """Each seed the sim plays: End is introduced before it is first needed, in a quiet slot or not."""
    assert check_introductions(library(), seed, SHORT) == ()


def _new(lib: Library) -> list[str]:
    """The violations a planted list adds to the shipped one's, each as player and detail."""
    shipped = {(f.player, f.violation.detail) for f in check_introductions(library(), 1, SHORT)}
    return sorted(f"{f.player}: {f.violation.detail}" for f in check_introductions(lib, 1, SHORT)
                  if (f.player, f.violation.detail) not in shipped and f.violation.invariant == INTRO_LATE)


def test_a_step_placed_after_its_need_turns_it_red():
    """The want's step waiting for a night that is short of hours never comes, and the want is made all the same."""
    assert _new(_moved(library(), "make_want", "night_short")) == [
        f"introduced_{p}: make_want needed on day 2 morning before it was introduced" for p in ("diligent", "obliging")]


def test_without_need_beating_spacing_a_step_comes_late_and_it_turns_red(monkeypatch: pytest.MonkeyPatch):
    """Every step held to one a quiet moment, as before the design session's ruling: the wall's note takes day 1's first
    quiet moment, and the slot passing, needed there too, waits, so the morning passes before it is introduced, by an End
    still greyed."""
    monkeypatch.setattr(introduce_module, "AT_NEED", ())
    assert sorted(f"{f.player}: {f.violation.detail}" for f in check_introductions(library(), 1, SHORT)) == [
        "introduced_diligent: on day 1 morning the only ways forward are greyed: end_done_slot,end_slot",
        "introduced_diligent: slot_passes needed on day 1 morning before it was introduced"]


def test_a_state_whose_only_way_forward_is_greyed_turns_it_red(monkeypatch: pytest.MonkeyPatch):
    """End's step never comes and no slot closes on Go on: a quiet slot then has only the greyed End."""
    monkeypatch.setattr(introduced, "slot_done", _never)
    lib = _moved(library(), "end", "night_short")
    found = check_introductions(replace(lib, content=replace(lib.content, introductions=tuple(
        s for s in lib.content.introductions if s.id != "slot_passes"))), 1, 2)
    greyed = [f.violation.detail for f in found if f.violation.invariant == INTRO_GREYED]
    assert greyed and all(d.endswith("greyed: end_slot") for d in greyed)
