import pytest

from gotobeds_app.content import Library
from gotobeds_app.engine import keepings_paid
from gotobeds_app.sim import NOT_CHECKED, check_branches, check_cases, play
from gotobeds_app.sim import main as sim_main
from gotobeds_app.sim.branches import Branch
from gotobeds_app.sim.main import main, target_day
from tests.sim_contract.lib import library

SEEDS = (1, 2, 3)


@pytest.mark.parametrize("player", ["random", "diligent", "obliging"])
@pytest.mark.parametrize("seed", SEEDS)
def test_the_shipped_content_plays_with_no_invariant_broken(seed: int, player: str):
    run = play(library(), seed, player, target_day(library()))
    assert run.failures == ()
    assert run.state.day >= target_day(library())
    assert len(run.readout.played_days) == len(library().content.days.played)
    assert run.readout.total() and run.readout.minutes > 0


def test_the_diligent_player_serves_the_commissions_and_lapses_none():
    run = play(library(), 1, "diligent", target_day(library()))
    assert run.readout.diagnoses == 7 and run.readout.lapsed == 0  # Bryony's two, Wat's two, Lettice's two and Abner's
    assert run.readout.releasings == 2  # Maud's nights and the almswoman
    assert (run.readout.makes, run.readout.hand_overs) == (1, 1)  # the sleep tea, made and handed over


def test_wats_visit_is_played_both_ways_with_nothing_broken():
    """The diligent player tells Wat what the chart showed; the obliging one renews Kit's keeping and threads it."""
    told, renewed = (play(library(), 1, player, target_day(library())) for player in ("diligent", "obliging"))
    assert told.failures == renewed.failures == ()
    assert dict(told.state.results)["wat_kit_renewal"] == "wat_told" and keepings_paid(told.state) == 1  # Gran's alone
    assert dict(renewed.state.results)["wat_kit_renewal"] == "kit_kept" and keepings_paid(renewed.state) == 2  # the ferryman's falls due on day 42, after this run ends


def test_mother_sedges_rings_play_to_the_day_the_last_ring_has_given_way_or_been_renewed():
    """The diligent player releases the almswoman, the one the chart shows kept for the wrong reason, and renews the
    other two inside their slack days: it never waits past a ring it could renew, so no year-long wait lapses them."""
    run = play(library(), 1, "diligent", 47)
    assert run.failures == () and 47 <= run.state.day <= 60
    assert dict(run.state.results)["wat_sedge_rings"] == "almswoman_freed"
    assert ("sedge_alms", "released") in run.state.released
    assert {h.ring for h in run.state.wall if h.due is not None and h.due > 60} >= {"sedge_ferry", "sedge_girl"}
    assert not [r for r, how in run.state.released if how == "lapsed"]


def test_gran_is_kept_whoever_asked():
    for player in ("diligent", "obliging"):
        run = play(library(), 1, player, target_day(library()))
        assert dict(run.state.results)["bryony_keep_gran"] == "gran_kept"
        assert [ring for ring, _ in run.state.asked].count("gran") == 1


def test_a_seed_plays_the_same_every_time():
    first, again = (play(library(), 2, "random", 8) for _ in range(2))
    assert first.log == again.log and first.state == again.state and first.log


def test_seeds_differ():
    logs = {play(library(), seed, "random", 8).log for seed in range(1, 6)}
    assert len(logs) > 1


def test_every_shipped_case_solves_with_no_shortcut():
    assert check_cases(library()) == []


def test_what_cannot_be_checked_yet_is_named():
    assert NOT_CHECKED == {}


def test_the_command_line_prints_readouts_and_the_unchecked(capsys: pytest.CaptureFixture[str],
                                                           monkeypatch: pytest.MonkeyPatch):
    """Branches are checked one per test in `branch_contract/test_sim.py`; here one stands in, to keep under the ceiling."""
    def one_branch(lib: Library) -> tuple[Branch, ...]:
        return check_branches(lib, frozenset({"bryony_slept"}))

    monkeypatch.setattr(sim_main, "check_branches", one_branch)
    assert main(["--seeds", "1", "--days", "8"]) == 0
    out = capsys.readouterr().out
    for event in ("sim.day", "sim.run", "sim.done"):
        assert f"event={event}" in out
    assert out.count("event=sim.run") == 3 and "minutes=" in out
