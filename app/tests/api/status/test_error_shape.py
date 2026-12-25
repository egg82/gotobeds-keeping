"""The errors the framework raises itself answer like the API's own (api/errors.py): `{"error": code}`, named by the
build that answered. An unknown path, a method no route takes, and a body the JSON parser refuses for a reason other
than bad syntax (an integer past Python's digit limit, bytes that are not UTF-8). A lower-case method is refused the
same way, but the test client upper-cases every method, so it cannot send one."""
import pytest
from fastapi.testclient import TestClient
from httpx2 import Response

from gotobeds_app.build_header import BUILD_HEADER, SERVER_HEADER

W = {"Origin": "https://testserver", "Content-Type": "application/json"}
LONG_INT = b'{"after": ' + b"1" * 4401 + b', "kind": "name", "payload": {}}'
NOT_UTF8 = b'{"after": 0, "kind": "\xff", "payload": {}}'


def assert_error(answer: Response, status: int, code: str) -> None:
    assert (answer.status_code, answer.json()) == (status, {"error": code})
    assert answer.headers[BUILD_HEADER] and answer.headers[SERVER_HEADER] == "api"


def test_an_unknown_path_is_not_found(app_client: TestClient):
    assert_error(app_client.get("/api/nonexistent"), 404, "not_found")


@pytest.mark.parametrize("method", ["PATCH", "PUT", "DELETE"])
def test_a_method_no_route_takes_is_method_not_allowed(app_client: TestClient, method: str):
    answer = app_client.request(method, "/api/saves", headers=W)
    assert_error(answer, 405, "method_not_allowed")
    assert "GET" in answer.headers["allow"]  # Starlette's Allow names the first route matching the path, kept as sent


@pytest.mark.parametrize("path, sent", [("/api/saves/1/commands", LONG_INT), ("/api/join", LONG_INT),
                                        ("/api/saves/1/commands", NOT_UTF8), ("/api/join", NOT_UTF8),
                                        ("/api/page-events", NOT_UTF8)])  # page-events' own cap is under LONG_INT
def test_a_body_the_parser_refuses_is_bad_request(app_client: TestClient, path: str, sent: bytes):
    assert_error(app_client.post(path, content=sent, headers=W), 422, "bad_request")


def test_the_cap_and_the_origin_check_answer_as_before(app_client: TestClient):
    assert_error(app_client.post("/api/saves/1/commands", content=b"[" + b"1," * 9000 + b"1]", headers=W), 413, "too_large")
    assert_error(app_client.post("/api/saves", headers={"Origin": "https://evil.example"}), 403, "origin")


@pytest.mark.xfail(strict=True, reason="urlsplit raises on an unclosed bracket, so the Origin check answers a plain 500")
def test_an_origin_that_does_not_parse_is_refused_as_foreign(app_client: TestClient):
    assert_error(app_client.post("/api/saves", headers={"Origin": "https://["}), 403, "origin")
