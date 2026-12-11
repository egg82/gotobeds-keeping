"""The branch steering aims a trade and a call-back: the echoes that wait on a trade done or a calling made come in a run
steered to them (docs/engineering/simulator.md). The one `reed_salve` goes to the trade aimed, and the years go to the
calling aimed."""
import pytest

from gotobeds_app.engine import Command, State, World, new_game
from gotobeds_app.sim import check_branches
from gotobeds_app.sim.branches import check, steer
from gotobeds_app.sim.branches.rivals import rivals
from gotobeds_app.sim.branches.steer import Aim
from tests.sim_contract.lib import library

ECHOES = ["echo_bryony_fen_salved", "echo_bryony_reeds_salved", "echo_josiah_shawl_kept"]


def _came(beat: str) -> bool:
    [branch] = check_branches(library(), frozenset({beat}), checked=False)
    return branch.came and not branch.failures


@pytest.mark.parametrize("beat", ECHOES)
def test_each_echo_that_waits_on_a_trade_or_a_calling_comes_in_a_steered_run(beat: str):
    assert _came(beat)


def test_a_trade_for_the_one_reed_salve_leaves_the_other_trades_that_want_it_alone():
    world = library().world()
    assert dict(rivals(world, "bryony_fen_edge")) == {"wilf_eels": "left", "bryony_reed_cuts": "left"}
    assert dict(rivals(world, "wilf_eels")) == {"bryony_fen_edge": "left", "bryony_reed_cuts": "left"}
    assert rivals(world, "josiah_cart") == (), "a trade nothing else wants has no rival"
    assert rivals(world, "bryony_gran_tired") == (), "an ask is no trade"
    chain = dict(check.aims(world, "bryony_reed_cuts", "traded"))
    assert chain["bryony_reed_cuts"] == "traded" and chain["bryony_fen_edge"] == chain["wilf_eels"] == "left"


def test_without_leaving_the_rival_trades_alone_the_trade_is_refused_for_stock(monkeypatch: pytest.MonkeyPatch):
    def none(world: World, beat: str) -> tuple[Aim, ...]:
        return ()

    monkeypatch.setattr(check, "rivals", none)
    assert not _came("echo_bryony_fen_salved")


def test_without_sparing_the_years_the_calling_takes_the_last_of_them_and_the_run_ends_first(monkeypatch: pytest.MonkeyPatch):
    def always(state: State, world: World, aims: tuple[Aim, ...], command: Command) -> bool:
        return True

    monkeypatch.setattr(steer, "_spares_years", always)
    assert not _came("echo_josiah_shawl_kept")


def test_only_an_aim_at_a_calling_s_outcome_is_a_call_back_still_to_make():
    """A route that takes a pick which owes a calling (`hob_moss_owed`) leaves the calling to the player, so the walk into
    the marsh it aims at is not held back."""
    world = library().world()
    state = new_game(1, world)
    assert steer.calls_owed(state, world, (("josiah_shawl", "shawl_called"),)) == 1
    assert steer.calls_owed(state, world, (("hob_moss", "hob_moss_owed"),)) == 0
    assert steer.calls_owed(state, world, (("josiah_shawl", "left"),)) == 0
