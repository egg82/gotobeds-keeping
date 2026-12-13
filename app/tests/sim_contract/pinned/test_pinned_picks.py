"""Seeded runs whose story picks are pinned (Gran's keeping, the almswoman's freeing): what they pay by the May fair and
what they break on the way. The steps are checked in two windows and the whole run's checks (the log's replay, the break
days' marks) in a third, each playing the run again unchecked up to its own days, so no one test plays it all checked."""
import pytest

from gotobeds_app.engine import Choose, keepings_paid
from gotobeds_app.sim import play
from gotobeds_app.sim.branches.steer import pinned
from gotobeds_app.sim.players import PLAYERS
from gotobeds_app.sim.replay import check_replay
from gotobeds_app.sim.story.echo_weeks import check_echo_weeks
from tests.sim_contract.lib import library

MAY_FAIR_ENDS = 90
"""The morning after the May fair: Wat's keepings and their renewals are counted to here, before the summer's."""
GRAN_ASKED_BY = {who: (("bryony_keep_gran", who),) for who in ("bryony_asked", "you_asked")}
"""Day 23's one story pick that changes what a run pays: who asked for Gran's keeping. A test that depends on it names the
pick, because the player's own choice comes from the seed's random stream and moves with any change in the commands before."""
ALMSWOMAN_FREED = ("wat_sedge_rings", "almswoman_freed")
"""Day 40's winning answer that frees Mother Sedge's almswoman rather than letting her ring lapse: named for the same reason."""
WINDOWS = (range(0, 45), range(45, MAY_FAIR_ENDS))
Pins = tuple[int, str, str, tuple[tuple[str, str], ...]]
"""Seed, player, who asked for Gran's keeping, and the other answers pinned."""
TOLD: Pins = (3, "diligent", "bryony_asked", (ALMSWOMAN_FREED,))
"""A witness seed: diligent play on it still gives `wat_told`. Wat's answer is the diligent player's own random pick, so the seed moves with any change to the days before it."""
KEPT: Pins = (1, "obliging", "you_asked", ())


def _playing(seed: int, player: str, asked_by: str, aims: tuple[tuple[str, str], ...], checked: bool | range = False):
    return play(library(), seed, player, MAY_FAIR_ENDS, using=pinned(PLAYERS[player], (*GRAN_ASKED_BY[asked_by], *aims)), checked=checked)


def _whole_run_checks(seed: int, player: str, asked_by: str, aims: tuple[tuple[str, str], ...]):
    run = _playing(seed, player, asked_by, aims)
    assert run.failures == () and run.log
    assert check_replay(seed, run.log, library().world(), run.state) == []
    assert check_echo_weeks(library(), run.readout, run.state) == []
    return run


@pytest.mark.parametrize("window", WINDOWS, ids=lambda w: f"from day {w.start}")
@pytest.mark.parametrize("pins", [TOLD, KEPT], ids=["wat_told", "kit_kept"])
def test_wats_visit_plays_with_no_invariant_broken_in_each_window(pins: Pins, window: range):
    assert _playing(*pins, checked=window).failures == ()


def test_wats_visit_is_told_what_the_chart_showed_and_the_whole_run_checks_out():
    told = _whole_run_checks(*TOLD)
    assert dict(told.state.results)["wat_kit_renewal"] == "wat_told" and keepings_paid(told.state) == 4  # Gran's, Mother Sedge's other two renewed once the almswoman is freed, and Bryony's at the May fair


def test_wats_visit_has_kits_keeping_renewed_and_threaded_and_the_whole_run_checks_out():
    renewed = _whole_run_checks(*KEPT)
    assert dict(renewed.state.results)["wat_kit_renewal"] == "kit_kept" and keepings_paid(renewed.state) == 3  # Kit's, Gran's and the almswoman's; the ferryman, chosen to give way on day 40, is never renewed


@pytest.mark.parametrize("asked_by", GRAN_ASKED_BY)
@pytest.mark.parametrize("player", ["diligent", "obliging"])
def test_gran_is_kept_whoever_asked(player: str, asked_by: str):
    run = _playing(1, player, asked_by, ())
    assert dict(run.state.results)["bryony_keep_gran"] == "gran_kept"
    assert [ring for ring, _ in run.state.asked].count("gran") == 1


@pytest.mark.parametrize("seed", range(1, 6))
@pytest.mark.parametrize("asked_by", GRAN_ASKED_BY)
def test_a_pinned_pick_is_taken_on_every_seed_and_leaves_the_rest_of_the_run_alone(asked_by: str, seed: int):
    """Seeds 1 to 5 of the diligent player pick both ways unpinned; pinned, each takes the aimed one, and only the pick
    differs from the seed's own run."""
    own = play(library(), seed, "diligent", 24, checked=False)
    pinned_run = play(library(), seed, "diligent", 24, using=pinned(PLAYERS["diligent"], GRAN_ASKED_BY[asked_by]), checked=False)
    assert [c.pick for c in pinned_run.log if isinstance(c, Choose)] == [asked_by]
    assert [c for c in own.log if not isinstance(c, Choose)] == [c for c in pinned_run.log if not isinstance(c, Choose)]
