import pytest

from gotobeds_app.sim import NOT_CHECKED, check_cases, play
from gotobeds_app.sim.main import main, target_day
from tests.sim_contract.lib import library

SEEDS = (1, 2, 3)


@pytest.mark.parametrize("player", ["random", "diligent"])
@pytest.mark.parametrize("seed", SEEDS)
def test_the_shipped_content_plays_with_no_invariant_broken(seed: int, player: str):
    run = play(library(), seed, player, target_day(library()))
    assert run.failures == ()
    assert run.state.day >= target_day(library())
    assert len(run.readout.played_days) == len(library().content.days.played)
    assert run.readout.total() and run.readout.minutes > 0


def test_the_diligent_player_serves_the_commissions_and_lapses_none():
    run = play(library(), 1, "diligent", target_day(library()))
    assert run.readout.diagnoses == 2 and run.readout.lapsed == 0  # Bryony's and Wat's
    assert (run.readout.makes, run.readout.hand_overs) == (1, 1)  # the sleep tea, made and handed over


def test_a_seed_plays_the_same_every_time():
    first, again = (play(library(), 2, "random", 8) for _ in range(2))
    assert first.log == again.log and first.state == again.state and first.log


def test_seeds_differ():
    logs = {play(library(), seed, "random", 8).log for seed in range(1, 6)}
    assert len(logs) > 1


def test_every_shipped_case_solves_with_no_shortcut():
    assert check_cases(library()) == []


def test_what_cannot_be_checked_yet_is_named():
    assert set(NOT_CHECKED) == {"ingredient_window"}


def test_the_command_line_prints_readouts_and_the_unchecked(capsys: pytest.CaptureFixture[str]):
    assert main(["--seeds", "1"]) == 0
    out = capsys.readouterr().out
    for event in ("sim.not_checked", "sim.day", "sim.run", "sim.done"):
        assert f"event={event}" in out
    assert out.count("event=sim.run") == 2 and "minutes=" in out
