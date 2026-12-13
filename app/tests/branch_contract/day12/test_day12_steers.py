"""The steered player reaches each state day 12's echo pair waits on (#1080): it buys the cart lot an aimed hand-over
lacks, lets an aimed promise go once it is made, and holds an aimed visit unmet by ending its slot while another beat is
at the counter, setting a held-back promise aside the slot before when nothing else would be. Each control turns that
move off and the same half no longer comes."""
import pytest

from gotobeds_app.sim import check_branches
from gotobeds_app.sim.branches import steer
from tests.sim_contract.lib import library


def _none(*_: object) -> None:
    return None


def _came(beat: str, state: str) -> bool:
    branches = check_branches(library(), frozenset({beat}), frozenset({state}), checked=False)
    return bool(branches) and all(b.came and not b.failures for b in branches)


def test_amos_aimed_handed_over_buys_the_camphor_the_ointment_needs() -> None:
    assert _came("echo_break_12a", "gave_comfrey")


def test_without_the_cart_lot_bought_amos_is_never_handed_his_ointment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(steer, "cart_toward", _none)
    assert not _came("echo_break_12a", "gave_comfrey")


def test_ivy_aimed_let_go_is_let_go_once_promised() -> None:
    assert _came("echo_break_12a", "let_go")


def test_without_letting_go_ivy_s_promise_stays_owed(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(steer, "let_promise_go", _none)
    assert not _came("echo_break_12a", "let_go")


def test_amos_aimed_unmet_goes_by_unreached_as_his_morning_ends() -> None:
    assert _came("echo_break_12b", "unmet")


def test_without_ending_the_slot_ahead_of_him_amos_is_met(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(steer, "hold_unmet", _none)
    assert not _came("echo_break_12b", "unmet")


def test_ivy_aimed_unmet_beside_amos_handed_over_goes_by_behind_a_call_back() -> None:
    assert _came("echo_break_12a", "unmet")


def test_without_the_call_back_ahead_ivy_beside_amos_handed_over_is_met(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(steer, "call_ahead", _none)
    assert not _came("echo_break_12a", "unmet")


def test_ivy_aimed_unmet_beside_amos_unmet_goes_by_behind_a_call_back() -> None:
    assert _came("echo_break_12c", "unmet")


def test_without_the_call_back_ahead_ivy_beside_amos_unmet_is_met(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(steer, "call_ahead", _none)
    assert not _came("echo_break_12c", "unmet")
