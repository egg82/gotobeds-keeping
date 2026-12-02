"""The branch run for Wat's cough on Kit, steered to turn Wat's grow-visit down, comes to it on day 246: the steered
player does not renew every ring on the wall into the walk into the marsh at Michaelmas, which would end the year at
day 241 before the cough can come."""
import pytest

from gotobeds_app.sim import check_branches
from tests.sim_contract.lib import library


@pytest.mark.xfail(strict=True, reason="the steered run renews Kit's ring at Michaelmas and walks into the marsh first")
def test_the_cough_comes_when_wats_grow_visit_was_declined() -> None:
    (branch,) = check_branches(library(), frozenset({"wat_kit_cough"}), frozenset({"declined"}))
    assert (branch.came, branch.failures) == (True, ())
