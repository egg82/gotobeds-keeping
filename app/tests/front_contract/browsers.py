"""Two browsers over HTTP: each a TestClient with its own cookie jar, driven only through the published routes.

Every client in a test comes from the same test address, so they share one code-guess count, as two browsers in one
household would."""
from collections.abc import Callable, Generator
from contextlib import contextmanager

from fastapi.testclient import TestClient
from httpx2 import Response

from gotobeds_app.api.app import create_app
from tests.guided import FIRST

W = {"Origin": "https://testserver"}
Maker = Callable[[int], TestClient]
Save = dict[str, object]


def new_save(browser: TestClient) -> Save:
    made = browser.post("/api/saves", headers=W)
    assert made.status_code == 201, made.text
    info: Save = made.json()
    return info


def saves(browser: TestClient) -> list[Save]:
    listed: list[Save] = browser.get("/api/saves").json()["saves"]
    return listed


def numbers(browser: TestClient) -> list[object]:
    return [s["number"] for s in saves(browser)]


def ids(browser: TestClient) -> list[object]:
    return [s["save_id"] for s in saves(browser)]


def with_saves(make_client: Maker, count: int) -> TestClient:
    """A browser whose account holds `count` saves (at least one, which makes the account)."""
    browser = make_client(1)
    for _ in range(count):
        new_save(browser)
    return browser


def code_of(browser: TestClient) -> str:
    made = browser.post("/api/transfer-code", headers=W)
    assert made.status_code == 200, made.text
    code: str = made.json()["code"]
    return code


def preview(browser: TestClient, code: str) -> Response:
    return browser.post("/api/join-preview", json={"code": code}, headers=W)


def join(browser: TestClient, code: str) -> Response:
    return browser.post("/api/join", json={"code": code}, headers=W)


def advance(browser: TestClient, save_id: object, after: int) -> None:
    """The next command of a save that just plays on: the guided First's answer when the log is empty (the engine holds
    the day until she is answered, `tests/guided.py`), else the slot ending."""
    command: dict[str, object] = ({"kind": "serve", "payload": {"visit": FIRST.visit, "condition": FIRST.condition, "remedy": FIRST.remedy}}
               if after == 0 else {"kind": "end_slot", "payload": {}})
    done = browser.post(f"/api/saves/{save_id}/commands", headers=W, json={"after": after, **command})
    assert done.status_code == 200, done.text


@contextmanager
def at_address(address: str) -> Generator[TestClient]:
    """A browser that reaches the app from `address`. Call it after a `make_client` in the test: that sets the database."""
    with TestClient(create_app(), base_url="https://testserver", client=(address, 50000)) as browser:
        yield browser
