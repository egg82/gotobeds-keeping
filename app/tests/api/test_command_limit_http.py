"""The commands limit over HTTP (accounts/interface.py): past it a command is a 429 `too_many_commands` and nothing is
written, another client still plays, and the refusal is logged under the client's tag, never its address. The limit is
shrunk through `limits.COMMAND`, so the test sends a handful of commands, never thousands."""
import logging
from collections.abc import Callable
from datetime import timedelta

import pytest
from fastapi.testclient import TestClient

from gotobeds_app import logs
from gotobeds_app.accounts import limits
from tests.front_contract.browsers import at_address

W = {"Origin": "https://testserver"}
Maker = Callable[[int], TestClient]
A, B = "198.51.100.7", "203.0.113.9"
N = 3


@pytest.fixture
def shrunk(make_client: Maker, monkeypatch: pytest.MonkeyPatch) -> None:
    make_client(1)  # sets the database the browsers below reach
    monkeypatch.setattr(limits, "COMMAND", limits.Limit("command", N, timedelta(days=1)), raising=False)


def toggle(browser: TestClient, save_id: int, after: int):
    return browser.post(f"/api/saves/{save_id}/commands", headers=W,
                        json={"after": after, "kind": "introduce_shop", "payload": {"on": after % 2 == 0}})


def played(browser: TestClient, times: int) -> int:
    save_id = int(browser.post("/api/saves", headers=W).json()["save_id"])
    for after in range(times):
        assert toggle(browser, save_id, after).status_code == 200
    return save_id


@pytest.mark.xfail(strict=True, reason="no limit on commands yet (hunt wave 2, W2-S3)")
def test_the_command_past_the_limit_is_a_429_too_many_commands_and_the_log_is_unchanged(shrunk: None):
    with at_address(A) as browser:
        save_id = played(browser, N)
        before = browser.get(f"/api/saves/{save_id}/state").json()
        refused = toggle(browser, save_id, N)
        assert (refused.status_code, refused.json()) == (429, {"error": "too_many_commands"})
        after = browser.get(f"/api/saves/{save_id}/state").json()
        assert after["commands"] == N and after == before


@pytest.mark.xfail(strict=True, reason="no limit on commands yet (hunt wave 2, W2-S3)")
def test_another_client_is_not_refused_and_the_count_spans_one_clients_saves(shrunk: None):
    with at_address(A) as first:
        played(first, N - 1)
        other_save = played(first, 1)
        assert toggle(first, other_save, 1).status_code == 429
    with at_address(B) as second:
        played(second, N)


@pytest.mark.xfail(strict=True, reason="no limit on commands yet (hunt wave 2, W2-S3)")
def test_a_refusal_is_logged_with_the_clients_tag_and_counts_never_its_address(
        shrunk: None, capsys: pytest.CaptureFixture[str], caplog: pytest.LogCaptureFixture):
    logs.setup({"LOG_LEVEL": "debug"})
    caplog.set_level(logging.DEBUG)
    with at_address(A) as browser:
        save_id = played(browser, N)
        assert toggle(browser, save_id, N).status_code == 429
    out = capsys.readouterr().out
    seen = out + "\n".join(f"{r.getMessage()} {getattr(r, 'fields', '')}" for r in caplog.records)
    refusals = [line for line in out.splitlines() if "event=limit.refused" in line and "kind=command" in line]
    assert refusals, out[-2000:]
    assert all("client=" in line and f"count={N}" in line and f"limit={N}" in line for line in refusals)
    assert A not in seen and "198.51.100" not in seen
