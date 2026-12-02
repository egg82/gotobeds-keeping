"""The 429 over HTTP for both routes, and that a browser holding a session is never limited on POST /api/saves.
The app's clock is its own, so these tests count and read the header's range; the window edges are the service tests'."""
import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from gotobeds_app.accounts.interface import ACCOUNTS_PER_CLIENT, GUESSES_PER_CLIENT

W = {"Origin": "https://testserver"}
Maker = Callable[[int], TestClient]
SPEC = Path(__file__).resolve().parents[2] / "client" / "generated" / "openapi.json"


def start(c: TestClient):
    return c.post("/api/saves", headers=W)


def guess(c: TestClient, code: str = "ZZZZ-ZZZZ"):
    return c.post("/api/join", json={"code": code}, headers=W)


def check_429(r: Any, window: int) -> None:
    assert (r.status_code, r.json()) == (429, {"error": "rate_limited"})
    assert r.headers["content-type"].startswith("application/json")
    wait = r.headers["retry-after"]
    assert wait.isdigit() and window - 60 <= int(wait) <= window
    assert not r.headers.get_list("set-cookie")


@pytest.mark.parametrize("route", ["/api/saves", "/api/join"])
def test_the_spec_declares_the_429_and_its_retry_after_on_both_routes(route: str):
    spec = json.loads(SPEC.read_text())["paths"][route]["post"]["responses"]["429"]
    assert spec["headers"]["Retry-After"]["schema"]["type"] == "integer"
    assert spec["content"]["application/json"]["schema"]["$ref"].endswith("/ErrorBody")


def test_the_eleventh_new_account_is_a_429_with_retry_after_and_no_session(make_client: Maker):
    for _ in range(ACCOUNTS_PER_CLIENT):
        assert start(make_client(1)).status_code == 201
    late = make_client(1)
    check_429(start(late), 3600)
    assert late.get("/api/me").json() == {"account": False}


def test_a_browser_that_holds_a_session_is_never_limited_on_post_saves(make_client: Maker):
    holder = make_client(1)
    assert start(holder).status_code == 201
    for _ in range(ACCOUNTS_PER_CLIENT - 1):
        assert start(make_client(1)).status_code == 201
    check_429(start(make_client(1)), 3600)
    assert start(holder).status_code == 201
    assert holder.get("/api/me").json() == {"account": True}


def test_the_eleventh_join_is_a_429_whatever_the_code_and_a_right_code_is_not_spent(make_client: Maker):
    host, guest = make_client(1), make_client(1)
    start(host)
    code = host.post("/api/transfer-code", headers=W).json()["code"]
    for _ in range(GUESSES_PER_CLIENT):
        assert guess(guest).status_code == 400
    check_429(guess(guest, code), 3600)
    check_429(guess(guest, "not even a code"), 3600)
    assert guest.get("/api/me").json() == {"account": False}


def test_every_kind_of_join_try_is_counted_over_http(make_client: Maker):
    guest = make_client(1)
    for body in ("", "!!", "ZZZZ-ZZZZ", "aaaa bbbb", "x" * 200):
        assert guess(guest, body).status_code == 400
    for _ in range(GUESSES_PER_CLIENT - 5):
        guess(guest)
    check_429(guess(guest), 3600)


def anon(c: TestClient) -> TestClient:
    """`c` with an empty cookie jar, a browser that has never been here: the limits count the address, not the app."""
    c.cookies.clear()
    return c


def test_the_two_limits_are_separate_over_http(make_client: Maker):
    c = make_client(1)
    for _ in range(GUESSES_PER_CLIENT):
        guess(anon(c))
    check_429(guess(anon(c)), 3600)
    for _ in range(ACCOUNTS_PER_CLIENT):
        assert start(anon(c)).status_code == 201
    check_429(start(anon(c)), 3600)
    check_429(guess(anon(c)), 3600)
