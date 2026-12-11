"""Every aimed policy can reach the ending it aims at (docs/decisions/trust.md, "Every way and ending has two routes"):
played without its noise, each variant whose row needs more than trust reaches its row. The rate with noise is the
nightly `--reach` readout's, never a failure; this pins the steering under it, one run a variant."""
from dataclasses import replace

import pytest

from gotobeds_app.services import shipped
from gotobeds_app.sim import play
from gotobeds_app.sim.policies import load_policies
from gotobeds_app.sim.policies.runs import ending_day, policy_player

POLICIES = {p.name: p for p in load_policies()}
NEEDS_MORE_THAN_TRUST = (
    ("aims_two", "led_home"),  # Lettice's way is finished only by keeping the cups, which earns no trust
    ("aims_two", "boots_that_fit"),  # Bryony's way left unfinished, and Kit still kept
    ("aims_one", "sent_home"),  # the cups again
)


@pytest.mark.xfail(strict=True, reason="#821: the trust aims miss what these rows need beyond trust")
@pytest.mark.parametrize(("name", "aim"), NEEDS_MORE_THAN_TRUST)
def test_a_noiseless_aimed_policy_reaches_the_row_it_aims_at(name: str, aim: str):
    lib = shipped()
    world = lib.world()
    sure = replace(POLICIES[name], miss=0.0, neglect=1.0)
    run = play(lib, 1, f"{name}:{aim}", ending_day(world), using=policy_player(world, sure, aim, 1), checked=False)
    assert run.state.ending is not None and run.state.ending.id == aim
