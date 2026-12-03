"""A write route refuses a body over the cap with 413 before it is parsed or any session or limit runs, whether the
length is declared or the body is chunked."""
import json
from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from gotobeds_app.api.routing.body_cap import MAX_BODY

W = {"Origin": "https://testserver", "Content-Type": "application/json"}
OVER = 2 * MAX_BODY
WRITES = ["/api/join", "/api/join-preview", "/api/saves/1/commands", "/api/achievements/seen", "/api/saves", "/api/transfer-code"]


def padded() -> bytes:
    return json.dumps({"code": "x", "pad": "z" * OVER}).encode()


def chunked() -> Iterator[bytes]:
    yield b'{"code": "x", "pad": "'
    yield b"z" * OVER
    yield b'"}'


@pytest.mark.parametrize("path", WRITES)
def test_an_oversized_body_is_refused_before_it_is_parsed(app_client: TestClient, path: str):
    sent = app_client.post(path, content=padded(), headers=W)
    assert (sent.status_code, sent.json()) == (413, {"error": "too_large"})


@pytest.mark.parametrize("path", WRITES)
def test_an_oversized_chunked_body_is_refused(app_client: TestClient, path: str):
    sent = app_client.post(path, content=chunked(), headers=W)
    assert (sent.status_code, sent.json()) == (413, {"error": "too_large"})


def test_a_body_at_the_cap_is_read(app_client: TestClient):
    code = json.dumps({"code": "x"})
    body = code[:-1] + ' ' * (MAX_BODY - len(code)) + '}'
    assert len(body) == MAX_BODY
    assert app_client.post("/api/join", content=body, headers=W).status_code == 400
