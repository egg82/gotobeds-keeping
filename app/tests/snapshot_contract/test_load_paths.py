"""The ways a read loads a save this build wrote, pinned by what the API answers and how many commands it replays: a
snapshot this build made at the log's end, no snapshot at all, and a log the rules refuse (docs/decisions/days.md, "The
game is deterministic; chance decides flavour only")."""
from collections.abc import Callable

import pytest
from fastapi.testclient import TestClient

from gotobeds_app.saves.interface import Command
from tests.snapshot_contract.served import Served, served

AT = 20
REFUSED = Command("serve", {"visit": "nobody_here", "remedy": "x", "condition": "y"})


@pytest.fixture
def save(make_client: Callable[[int], TestClient]) -> Served:
    return served(make_client)


def refused_lines(caplog: pytest.LogCaptureFixture) -> list[tuple[object, ...]]:
    found = [getattr(r, "fields", {}) for r in caplog.records if r.getMessage() == "save.replay_refused"]
    return [(f["save"], f["position"], f["reason"]) for f in found]


def test_a_snapshot_this_build_made_at_the_logs_end_is_read_and_nothing_replays(save: Served, replayed: list[int]):
    save.plant(AT, save.wire_at(AT))
    for _ in range(2):
        assert save.seen(save.state()) == save.should_see(AT)
    assert replayed == [0, 0]


def test_with_no_snapshot_the_whole_log_replays_once_and_later_reads_replay_nothing(save: Served, replayed: list[int]):
    save.plant(AT, None)
    for _ in range(3):
        assert save.seen(save.state()) == save.should_see(AT)
    assert replayed[0] == AT and replayed[1:] == [0, 0]


@pytest.mark.parametrize("snapshot", [True, False], ids=["after-a-snapshot", "from-the-seed"])
def test_a_log_the_rules_refuse_answers_save_refused_at_the_refused_commands_position(
        save: Served, snapshot: bool, caplog: pytest.LogCaptureFixture):
    save.plant(AT, save.wire_at(AT) if snapshot else None)
    save.store.append(save.account, save.id, AT, [REFUSED])
    opened = save.client.get(f"/api/saves/{save.id}/state")
    assert (opened.status_code, opened.json()) == (503, {"error": "save_refused"})
    assert refused_lines(caplog)[-1] == (save.id, AT, "not_here")


def test_the_control_a_log_the_rules_accept_answers_its_state(save: Served, caplog: pytest.LogCaptureFixture):
    save.plant(AT, save.wire_at(AT))
    save.plant(AT + 1, None, start=AT)
    assert save.seen(save.state()) == save.should_see(AT + 1)
    assert refused_lines(caplog) == []
