"""The shop invariant (`sim/branches/shop.py`): the check goes red when content forces a working. The full run to the
ending day is the nightly simulator's (about a second, over the per-test budget a pull request holds to)."""
from dataclasses import replace

import pytest

from gotobeds_app.engine import State, World
from gotobeds_app.sim.branches import check_shop
from gotobeds_app.sim.violation import SHOP_REACHED
from tests.sim_contract.lib import library


def test_content_that_forces_a_working_turns_the_check_red(monkeypatch: pytest.MonkeyPatch):
    """A scene that records a keeping on the third day stands in for any content that forces one."""
    from gotobeds_app.engine import play as engine_play
    real = engine_play.write

    def forcing(state: State, world: World) -> State:
        after = real(state, world)
        return after if after.day < 3 or after.workings else replace(after, workings=((after.day, "keeping"),))

    assert check_shop(library(), 1, 4) == ()
    monkeypatch.setattr(engine_play, "write", forcing)
    found = check_shop(library(), 1, 4)
    assert [f.violation.invariant for f in found] == [SHOP_REACHED] and found[0].violation.detail.startswith("1 workings")
