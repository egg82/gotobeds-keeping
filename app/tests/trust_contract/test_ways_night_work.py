"""A way waiting on night work's result closes once the nights that could do it have passed (`engine/passing/reach.py`):
work owed settles at night, so a way finished by a morning's scene that waits on it is shown closed on that morning,
not left open for something else to close unseen (#486)."""
from dataclasses import replace

from gotobeds_app.engine import Reach, State, World, new_game, reach
from gotobeds_app.engine.day import Slot
from gotobeds_app.engine.state import Open
from tests.sim_contract.lib import library

GRAN = Open("nan_undo_gran", 89, None, "nan_undone", None, "gran_undone")
"""Nan's undoing of Gran's keeping, owed and due day 89: Bryony's offer that morning waits on its result."""


def _bryony_on(day: int, slot: Slot) -> tuple[Reach | None, World]:
    w = library().world()
    s: State = replace(new_game(1, w), day=day, slot=slot, ledger=(GRAN,), trust=(("bryony", 1),))
    return reach(s, w, "bryony"), w


def test_the_night_before_the_morning_scene_can_still_do_the_work() -> None:
    r, _ = _bryony_on(88, Slot.MORNING)
    assert r is not None and r.open


def test_the_morning_scene_comes_before_the_work_is_done() -> None:
    r, _ = _bryony_on(89, Slot.MORNING)
    assert r is not None and (r.finished, r.open) == (False, False)


def test_its_last_chance_is_the_day_before_the_scene_not_the_scenes_own() -> None:
    r, _ = _bryony_on(85, Slot.MORNING)
    assert r is not None and (r.open, r.risk, r.by, r.slot) == (True, "nan_undo_gran", 88, None)
