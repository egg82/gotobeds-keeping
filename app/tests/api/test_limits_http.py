"""The limits over HTTP: the 429 shape, who is limited, and that a browser with a session is not."""
import math
import time
from collections.abc import Callable
from typing import Any

from fastapi.testclient import TestClient

from gotobeds_app.accounts.interface import (ACCOUNT_WINDOW_S, ACCOUNTS_PER_CLIENT, GUESS_WINDOW_S,
                                             GUESSES_PER_CLIENT)
from gotobeds_app.api.app import create_app

W = {"Origin": "https://testserver"}
Maker = Callable[[int], TestClient]


def _assert_retry_after(refused: Any, window_s: int, started: float) -> None:
    """Retry-After counts from the oldest try, so it may be short of the window by the seconds the test spent."""
    spent = math.ceil(time.monotonic() - started)
    assert window_s - spent <= int(refused.headers["retry-after"]) <= window_s


def test_new_browsers_past_the_limit_get_429_with_retry_after_and_a_browser_with_a_session_does_not(make_client: Maker):
    first = make_client(1)
    started = time.monotonic()
    assert first.post("/api/saves", headers=W).status_code == 201
    for _ in range(ACCOUNTS_PER_CLIENT - 1):
        assert make_client(1).post("/api/saves", headers=W).status_code == 201
    refused = make_client(1).post("/api/saves", headers=W)
    assert (refused.status_code, refused.json()) == (429, {"error": "rate_limited"})
    _assert_retry_after(refused, ACCOUNT_WINDOW_S, started)
    assert not refused.headers.get_list("set-cookie")
    assert first.post("/api/saves", headers=W).status_code == 201


def test_guesses_past_the_limit_get_429_whatever_the_code(make_client: Maker):
    client = make_client(1)
    started = time.monotonic()
    for _ in range(GUESSES_PER_CLIENT):
        assert client.post("/api/join", json={"code": "AAAA-BBBB"}, headers=W).status_code == 400
    refused = client.post("/api/join", json={"code": "AAAA-BBBB"}, headers=W)
    assert (refused.status_code, refused.json()) == (429, {"error": "rate_limited"})
    _assert_retry_after(refused, GUESS_WINDOW_S, started)


def test_the_contract_publishes_the_429_and_its_header():
    spec: dict[str, Any] = create_app().openapi()
    for path in ("/api/saves", "/api/join"):
        answer: dict[str, Any] = spec["paths"][path]["post"]["responses"]["429"]
        assert answer["headers"]["Retry-After"]["schema"]["type"] == "integer"
