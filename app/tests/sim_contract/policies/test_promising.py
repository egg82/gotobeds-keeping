"""`yes_to_everything` takes every promise offered: it serves for the real problem, where plain `obliging` hands over what was asked."""
from gotobeds_app.engine import Serve
from gotobeds_app.sim import play
from gotobeds_app.sim.players import PLAYERS, Player
from gotobeds_app.sim.policies import load_policies
from gotobeds_app.sim.policies.runs import policy_player
from gotobeds_app.sim.run import steps
from tests.sim_contract.lib import library

OFFER = "bryony_gran_tired"
POLICIES = {p.name: p for p in load_policies()}


def _serve_of_the_offer(player: Player) -> tuple[Serve, int, int]:
    lib = library()
    world = lib.world()
    run = play(lib, 1, "promising", 2, using=player)
    for (before, after), command in zip(steps(run, world), run.log, strict=False):
        if isinstance(command, Serve) and command.visit == OFFER and after is not None:
            return command, len(before.ledger), len(after.ledger)
    raise AssertionError("the offer was never served")


def test_yes_to_everything_serves_the_offer_with_a_promise_and_plain_obliging_hands_over_the_request():
    _, before, after = _serve_of_the_offer(policy_player(library().world(), POLICIES["yes_to_everything"], None, 1))
    assert after == before + 1
    _, before, after = _serve_of_the_offer(PLAYERS["obliging"])
    assert after == before


def test_the_promising_policies_are_yes_to_everything_and_the_one_that_waits_for_the_green():
    assert [p.name for p in POLICIES.values() if p.promises] == ["yes_to_everything", "waits_for_the_green"]
