"""Steering a `when` on terms beside the job's own result (`sim/branches/terms.py`, `steer.py`): the result aimed at picks
which reply owes the work, a releasing's result included, and a secret aimed at on a later job is still offered,
because the patron's earlier jobs take nothing."""
from gotobeds_app.sim.branches import check_branches
from tests.sim_contract.lib import library


def test_a_term_is_taken_on_the_release_its_result_names_not_the_first_that_offers_it() -> None:
    [branch] = check_branches(library(), frozenset({"wat_rings_nothing"}), frozenset({"girl_freed"}), checked=False)
    assert branch.came and branch.run.failures == ()


def test_a_secret_on_a_later_job_is_reached() -> None:
    [branch] = check_branches(library(), frozenset({"abner_yesterday_salt"}), frozenset({"maud_yesterday"}), checked=False)
    assert branch.came and branch.run.failures == ()
