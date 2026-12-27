"""The shipped Saltcote count (gotobeds_app/content/data/saltcote.json) is true for every way Nan's keeping can stand: the
player is shown the number, and a wrong one looks like a right one. The rule itself is `tests/marsh_contract/`."""
import pytest

from gotobeds_app.engine import Slot, State, saltcote_counted
from gotobeds_app.services import shipped

LIB = shipped()


@pytest.mark.parametrize(("results", "count"), [
    ((("bryony_keep_gran", "gran_kept"),), 41),
    ((("bryony_keep_gran", "gran_kept"), ("nan_undo_gran", "gran_freed")), 41),  # freed before the count, still alive
    ((("bryony_keep_gran", "left"),), 40),
    ((), 40)])
def test_the_count_is_who_is_alive(results: tuple[tuple[str, str], ...], count: int) -> None:
    assert LIB.content.saltcote is not None
    state = State(seed=1, day=LIB.content.saltcote.day, slot=Slot.MORNING, hours_left=4, turn=0, results=results)
    assert saltcote_counted(state, LIB.world()) == count
