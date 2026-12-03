"""The ordinary customers' repeat readout (`Readout.customer_shares`, `sim.customers`): per season, the share of those
who came bringing a villager-and-problem pair already seen that season, printed beside `REPEAT_TARGET` with whether it
is over. A readout, never a failure (#429)."""
import logging

import pytest

from gotobeds_app.engine import Slot, State
from gotobeds_app.sim.readout import REPEAT_TARGET, Readout
from gotobeds_app.sim.report import print_customers
from gotobeds_app.sim.run import Run


def _readout(came: dict[str, list[str]]) -> Readout:
    readout = Readout()
    readout.came.update(came)
    return readout


def test_the_share_is_the_season_s_repeats_over_those_who_came_and_at_the_target_is_not_over():
    shares = _readout({"thaw": ["hob_a", "ivy_b", "hob_c", "hob_a"]}).customer_shares()
    assert REPEAT_TARGET == 0.25
    assert shares == {"thaw": (4, 1, 0.25, False)}


def test_a_season_past_the_target_reads_over():
    shares = _readout({"green": ["hob_a", "hob_a", "ivy_b"], "harvest": ["hob_a", "ivy_b"]}).customer_shares()
    assert shares["green"][1:] == (1, pytest.approx(1 / 3), True)
    assert shares["harvest"][1:] == (0, 0.0, False)


def test_the_printed_line_carries_the_share_the_target_and_whether_it_is_over(caplog: pytest.LogCaptureFixture):
    readout = _readout({"thaw": ["hob_a", "hob_a", "ivy_b"]})
    run = Run(1, "p", 2, State(seed=1, day=1, slot=Slot.MORNING, hours_left=4, turn=0), (), (), readout, 0)
    with caplog.at_level(logging.INFO, logger="gotobeds.sim"):
        print_customers(run, {"thaw": 34})
    fields = [getattr(r, "fields") for r in caplog.records if r.getMessage() == "sim.customers"]
    assert fields == [{"seed": 1, "player": "p", "season": "thaw", "came": 3, "repeats": 1, "repeat_rate": 0.33,
                       "target": 0.25, "over": True, "pool": 34}]
