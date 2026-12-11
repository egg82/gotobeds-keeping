"""Every aimed policy can reach the ending it aims at (docs/decisions/trust.md, "Every way and ending has two routes"):
played without its noise, each variant whose row needs more than trust reaches its row. The rate with noise is the
nightly `--reach` readout's, never a failure; this pins the steering under it, one run a variant."""
from dataclasses import replace

import pytest

from gotobeds_app.services import shipped
from gotobeds_app.sim import play
from gotobeds_app.sim.branches.trust import trust_aims
from gotobeds_app.sim.policies import load_policies
from gotobeds_app.sim.policies.rows import UnsteerableRow, row_aims
from gotobeds_app.sim.policies.runs import ending_day, policy_player

POLICIES = {p.name: p for p in load_policies()}
NEEDS_MORE_THAN_TRUST = (
    ("aims_two", "led_home"),  # Lettice's way is finished only by keeping the cups, which earns no trust
    ("aims_two", "boots_that_fit"),  # Bryony's way left unfinished, and Kit still kept
    ("aims_one", "sent_home"),  # the cups again
    ("careful", "everyone_else"),  # every fate met, which no trust earns
)


@pytest.mark.parametrize(("name", "aim"), NEEDS_MORE_THAN_TRUST)
def test_a_noiseless_aimed_policy_reaches_the_row_it_aims_at(name: str, aim: str):
    lib = shipped()
    world = lib.world()
    sure = replace(POLICIES[name], miss=0.0, neglect=1.0, diagnosis_error=0.0)
    run = play(lib, 1, f"{name}:{aim}", ending_day(world), using=policy_player(world, sure, aim, 1), checked=False)
    assert run.state.ending is not None and run.state.ending.id == aim


def test_a_row_needing_a_way_unfinished_that_no_asking_closes_fails_loudly():
    world = shipped().world()
    assert world.content.endings is not None
    boots = next(e for e in world.content.endings.endings if e.id == "boots_that_fit")
    aims = {b: s for p in boots.patrons for b, s in trust_aims(world, p, "close", world.content.endings.day - 1)}
    assert aims["bryony_keep_gran"] != "bryony_asked" and row_aims(world, boots, aims)["bryony_keep_gran"] == "bryony_asked"
    with pytest.raises(UnsteerableRow, match="wat's way"):
        row_aims(world, replace(boots, finished=("bryony",), unfinished=("wat",)), aims)
