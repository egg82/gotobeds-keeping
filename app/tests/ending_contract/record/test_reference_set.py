"""The counter's record over the simulator's reference set (docs/decisions/endings.md, "The counter's record"), each
player played through the sim's `play` to the morning after the ending day, when the record freezes: the careful,
diligent and yes-to-everything players keep the counter; the obliging player and the players who answer wrong on
purpose are poor for wrong remedies; the shut-door shop player is poor for broken promises. A pull request plays seed 1
of each but the three wrong-on-purpose policies, whose steered runs take about twice as long (the obliging player
stands for a poor record of wrong remedies there); the nightly plays the rest."""
import pytest

from gotobeds_app.engine.standing.record import record
from gotobeds_app.sim import Run, play
from gotobeds_app.sim.branches.shop import PLAYER as SHOP, shut_door
from gotobeds_app.sim.policies.load import load_policies, variants
from gotobeds_app.sim.policies.runs import ending_day, policy_player, run_name
from tests.sim_contract.lib import library

WANTED = {
    "careful": ("kept", "none"),
    "diligent": ("kept", "none"),
    "yes_to_everything": ("kept", "none"),
    "obliging": ("poor", "wrong"),
    "tries_every_answer": ("poor", "wrong"),
    "ties_the_knots_loose": ("poor", "wrong"),
    "takes_the_side_winners": ("poor", "wrong"),
    SHOP: ("poor", "broken"),
}
"""Each reference player's band and cause, as measured on every seed of 1 to 3 (#1089)."""
ODD = ("tries_every_answer", "ties_the_knots_loose", "takes_the_side_winners")


def _played(name: str, seed: int) -> Run:
    lib = library()
    world = lib.world()
    day = ending_day(world)
    if name == SHOP:
        return play(lib, seed, name, day, using=shut_door, checked=False)
    policy = next((p for p in load_policies() if p.name == name), None)
    if policy is None:
        return play(lib, seed, name, day, checked=False)
    aim = variants(world, policy)[0]
    return play(lib, seed, run_name(policy, aim), day, using=policy_player(world, policy, aim, seed), checked=False)


CASES = [(n, s) if s == 1 and n not in ODD else pytest.param((n, s), marks=pytest.mark.nightly)
         for s in (1, 2, 3) for n in WANTED]


@pytest.mark.parametrize("case", CASES, ids=lambda c: f"{c[0]}-seed{c[1]}")
def test_the_reference_set_lands_in_its_measured_band(case: tuple[str, int]) -> None:
    name, seed = case
    found = record(_played(name, seed).state, library().world())
    assert (found.band, found.cause) == WANTED[name], found
