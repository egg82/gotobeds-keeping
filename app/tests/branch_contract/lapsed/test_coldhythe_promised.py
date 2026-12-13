"""A Coldhythe death after a promised release that lapsed (#1023) is played, since the branch check steers no ring to
lapse (`check.SAVE_STATE_UNSTEERED`): a player who promises the release, leaves it undone and renews no Coldhythe ring
hears Wat's promised line on the death's day and not the plain one; one who renews the ring hears neither."""
import random

import pytest

from gotobeds_app.content import Library
from gotobeds_app.engine import Command, EndSlot, Renew, State, World
from gotobeds_app.sim.branches.check import aims
from gotobeds_app.sim.branches.steer import steered
from gotobeds_app.sim.players import Player
from gotobeds_app.sim.run import play
from tests.sim_contract.lib import library

DEATHS = [("ferry_release", "echo_sedge_ferry_promised", "echo_sedge_ferry_gone", 44),
          ("girl_release", "echo_sedge_girl_promised", "echo_sedge_girl_gone", 51),
          ("alms_release", "echo_alms_promise_lapsed", "echo_alms_ring_down", 54)]


def _sparing(player: Player) -> Player:
    def chooser(state: State, lib: Library, world: World, rng: random.Random) -> Command:
        command = player(state, lib, world, rng)
        return EndSlot() if isinstance(command, Renew) and command.ring.startswith("sedge_") else command
    return chooser


def _seen(outcome: str, day: int, spares: bool) -> set[str]:
    player = steered(aims(library().world(), "wat_sedge_rings", f"lapsed:{outcome}"))
    run = play(library(), 1, "steered", day + 1, using=_sparing(player) if spares else player, checked=False)
    return {beat for beat, _ in run.state.results}


@pytest.mark.parametrize("outcome,promised,plain,day", DEATHS)
def test_a_promised_release_left_undone_ends_in_wat_s_promised_line(outcome: str, promised: str, plain: str, day: int) -> None:
    seen = _seen(outcome, day, spares=True)
    assert promised in seen and plain not in seen


def test_a_ring_renewed_after_the_promise_lapsed_has_no_death_line() -> None:
    seen = _seen("ferry_release", 44, spares=False)
    assert not {"echo_sedge_ferry_promised", "echo_sedge_ferry_gone"} & seen
