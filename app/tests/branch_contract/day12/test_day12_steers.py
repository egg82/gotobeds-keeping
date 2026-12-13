"""The steered player reaches each state day 12's echo pair waits on (#1080): it buys the cart lot an aimed hand-over
lacks, lets an aimed promise go once it is made, and holds an aimed visit unmet by ending its slot while another beat is
at the counter."""
import pytest

from gotobeds_app.sim import check_branches
from tests.sim_contract.lib import library

RED = pytest.mark.xfail(strict=True, reason="#1080: the steered player has no such move yet")


def _came(beat: str, state: str) -> bool:
    [branch] = check_branches(library(), frozenset({beat}), frozenset({state}), checked=False)
    return branch.came and not branch.failures


@RED
def test_amos_aimed_handed_over_buys_the_camphor_the_ointment_needs() -> None:
    assert _came("echo_break_12a", "gave_comfrey")


@RED
def test_ivy_aimed_let_go_is_let_go_once_promised() -> None:
    assert _came("echo_break_12a", "let_go")


@RED
def test_amos_aimed_unmet_goes_by_unreached_as_his_morning_ends() -> None:
    assert _came("echo_break_12b", "unmet")
