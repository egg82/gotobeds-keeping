"""`POST /api/page-events`: an allowed report is logged with exactly its fields, and nothing else ever reaches the log."""

import json
from collections.abc import Callable

import pytest
from fastapi.testclient import TestClient

from gotobeds_app import logs
from gotobeds_app.api.app import create_app
from gotobeds_app.trace.events import MAX_BODY

ORIGIN = {"Origin": "https://testserver"}
PLANTED = "Bryony wept at the counter"
Lines = Callable[[], list[str]]


@pytest.fixture
def client(monkeypatch: pytest.MonkeyPatch) -> TestClient:
    monkeypatch.delenv("DATABASE_URL", raising=False)
    return TestClient(create_app(), base_url="https://testserver")


@pytest.fixture
def lines(capsys: pytest.CaptureFixture[str]) -> Lines:
    logs.setup({"LOG_LEVEL": "info"})
    capsys.readouterr()

    def read() -> list[str]:
        return [ln for ln in capsys.readouterr().out.splitlines() if "logger=gotobeds.page" in ln]

    return read


def post(client: TestClient, body: object):
    return client.post("/api/page-events", content=json.dumps(body), headers={**ORIGIN, "Content-Type": "application/json"})


def fields(line: str) -> dict[str, str]:
    out: dict[str, str] = {}
    for part in line.split(" "):
        key, _, value = part.partition("=")
        out[key] = value
    return out


def test_an_allowed_event_logs_exactly_its_fields(client: TestClient, lines: Lines):
    sent = post(client, {"kind": "minigame_close", "save": 7, "since": 3.25, "minigame": "threading", "case": "kit_ring",
                         "seconds": 41})
    assert sent.status_code == 204
    [line] = lines()
    got = fields(line)
    assert {k: got[k] for k in ("event", "kind", "save", "since", "minigame", "case", "seconds")} == {
        "event": "page.event", "kind": "minigame_close", "save": "7", "since": "3.25", "minigame": "threading",
        "case": "kit_ring", "seconds": "41.0"}
    assert set(got) == {"ts", "level", "logger", "event", "kind", "save", "since", "minigame", "case", "seconds"}


def test_a_first_event_with_no_save_leaves_both_out(client: TestClient, lines: Lines):
    assert post(client, {"kind": "panel_open", "panel": "front"}).status_code == 204
    [line] = lines()
    assert "save=" not in line and "since=" not in line and "panel=front" in line


def test_an_unknown_field_is_dropped_and_the_event_kept(client: TestClient, lines: Lines):
    assert post(client, {"kind": "refused", "save": 2, "target": "commit", "text": PLANTED, "name": "Wat"}).status_code == 204
    [line] = lines()
    assert "target=commit" in line
    assert "text=" not in line and "name=" not in line and "Bryony" not in line and "Wat" not in line


def test_an_unknown_kind_is_refused_and_not_logged(client: TestClient, lines: Lines):
    sent = post(client, {"kind": "said", "save": 2, "line": "hello"})
    assert (sent.status_code, sent.json()) == (422, {"error": "bad_request"})
    assert lines() == []


@pytest.mark.parametrize("planted", [
    {"kind": "dwell", "save": 2, "line": PLANTED, "seconds": 3},        # text where an id goes
    {"kind": "panel_open", "panel": "x" * 65},                          # an id past its cap
    {"kind": "error", "name": PLANTED, "source": "main.js:3"},          # text where a class name goes
    {"kind": "error", "name": "T" * 41, "source": "main.js:3"},         # a class name past its cap
    {"kind": "error", "name": "TypeError", "source": PLANTED},           # text where a source goes
    {"kind": "dwell", "save": 2, "line": "l1", "seconds": -1},          # a duration out of range
    {"kind": "long_task", "screen": PLANTED, "seconds": 1.2},           # text where a screen goes
    {"kind": "long_task", "screen": "counter", "seconds": -1},          # a duration out of range
    {"kind": "long_task", "screen": "counter"},                         # a stall with no duration
])
def test_text_or_an_oversized_field_never_reaches_the_log(client: TestClient, lines: Lines, planted: dict[str, object]):
    assert post(client, planted).status_code == 422
    assert lines() == []


def test_an_oversized_body_is_refused(client: TestClient, lines: Lines):
    padded = {"kind": "panel_open", "panel": "grimoire", "pad": "z" * MAX_BODY}
    sent = post(client, padded)
    assert (sent.status_code, sent.json()) == (413, {"error": "too_large"})
    assert lines() == []


def test_an_oversized_body_without_a_length_is_refused(client: TestClient, lines: Lines):
    def chunks():
        yield b'{"kind": "panel_open", "panel": "grimoire", "pad": "'
        yield b"z" * MAX_BODY
        yield b'"}'
    sent = client.post("/api/page-events", content=chunks(), headers={**ORIGIN, "Content-Type": "application/json"})
    assert sent.status_code == 413
    assert lines() == []


def test_an_error_logs_its_class_name_and_source(client: TestClient, lines: Lines):
    assert post(client, {"kind": "error", "save": 3, "name": "TypeError", "source": "main-ab12.js:40"}).status_code == 204
    [line] = lines()
    assert "name=TypeError" in line and "source=main-ab12.js:40" in line


def test_an_error_message_is_dropped_not_logged(client: TestClient, lines: Lines):
    assert post(client, {"kind": "error", "name": "TypeError", "source": "main.js:3", "message": PLANTED}).status_code == 204
    [line] = lines()
    assert "message=" not in line and "Bryony" not in line


def test_a_long_task_logs_its_screen_and_duration_and_drops_extras(client: TestClient, lines: Lines):
    assert post(client, {"kind": "long_task", "save": 3, "screen": "counter", "seconds": 1.4, "text": PLANTED}).status_code == 204
    [line] = lines()
    got = fields(line)
    assert (got["kind"], got["screen"], got["seconds"]) == ("long_task", "counter", "1.4")
    assert "text=" not in line and "Bryony" not in line
