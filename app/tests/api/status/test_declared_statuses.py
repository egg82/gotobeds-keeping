"""A route answers only the statuses it declares, and declares only the ones it can answer (api/errors.py, the specs'
`responses`): a failover on a case route is replayed, a validation failure is the API's own `{"error": "bad_request"}`,
and a save id outside bigint is a missing save."""
from collections.abc import Callable
from typing import Any

import psycopg
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import event

from gotobeds_app.db.engine import Database

ORIGIN = {"origin": "https://testserver"}
CASE_ROUTES = ["/api/saves/1/cases/nope", "/api/threadings/nope", "/api/callings/nope", "/api/forgettings/nope"]
OUT_OF_RANGE = [2**63, 2**64, 10**30, -(2**63) - 1]
SAVE_ROUTES = [("GET", ""), ("GET", "/state"), ("GET", "/schedule"), ("GET", "/grimoire"), ("GET", "/waitable"),
               ("GET", "/end-slot-preview"), ("GET", "/cases/bryony_gran_tired"), ("DELETE", ""), ("POST", "/commands")]


def fail_reads(client: TestClient, times: int) -> Callable[[], None]:
    """Makes the next `times` SQL statements raise a read-only failover; returns what undoes it."""
    app = client.app
    assert isinstance(app, FastAPI)
    database: Database = app.state.database
    engine = database.engine
    left = [times]

    def fail(*_: Any) -> None:
        if left[0]:
            left[0] -= 1
            raise psycopg.errors.ReadOnlySqlTransaction("read-only")

    event.listen(engine, "before_cursor_execute", fail)
    return lambda: event.remove(engine, "before_cursor_execute", fail)


@pytest.mark.parametrize("path", CASE_ROUTES)
def test_a_failover_on_a_case_route_is_replayed_once(app_client: TestClient, path: str) -> None:
    assert app_client.post("/api/saves", headers=ORIGIN).status_code == 201
    undo = fail_reads(app_client, 1)
    try:
        replayed = app_client.get(path)
    finally:
        undo()
    assert replayed.status_code == 404 and replayed.json() == {"error": "not_found"}


@pytest.mark.parametrize("path", CASE_ROUTES)
def test_a_second_failover_on_a_case_route_answers_503(app_client: TestClient, path: str) -> None:
    assert app_client.post("/api/saves", headers=ORIGIN).status_code == 201
    undo = fail_reads(app_client, 2)
    try:
        refused = app_client.get(path)
    finally:
        undo()
    assert refused.status_code == 503 and refused.json() == {"error": "save_unavailable"}
    assert refused.headers["retry-after"] == "5"


@pytest.mark.parametrize("save_id", OUT_OF_RANGE)
@pytest.mark.parametrize(("method", "suffix"), SAVE_ROUTES)
def test_a_save_id_outside_bigint_is_a_missing_save(app_client: TestClient, method: str, suffix: str, save_id: int) -> None:
    assert app_client.post("/api/saves", headers=ORIGIN).status_code == 201
    body: dict[str, Any] | None = {"after": 0, "kind": "end_slot", "payload": {}} if method == "POST" else None
    missing = app_client.request(method, f"/api/saves/{2**63 - 1}{suffix}", headers=ORIGIN, json=body)
    answer = app_client.request(method, f"/api/saves/{save_id}{suffix}", headers=ORIGIN, json=body)
    assert (answer.status_code, answer.json()) == (missing.status_code, missing.json()) == (404, {"error": "not_found"})


Spec = dict[str, Any]


def operations(spec: Spec) -> list[tuple[str, str, Spec]]:
    return [(m, p, o) for p, ops in spec["paths"].items() for m, o in ops.items()]


def can_fail_validation(spec_op: Spec) -> bool:
    params = spec_op.get("parameters", [])
    return "requestBody" in spec_op or any(p["in"] != "path" or p["schema"].get("type") != "string" for p in params)


def test_422_is_the_apis_error_body_on_exactly_the_operations_that_can_fail_validation(app_client: TestClient) -> None:
    spec = app_client.get("/openapi.json").json()
    assert "HTTPValidationError" not in spec["components"]["schemas"]
    seen = 0
    for method, path, op in operations(spec):
        declared = op["responses"].get("422")
        if declared is not None:
            body = "RefusedBody" if path.endswith("/commands") else "ErrorBody"  # a command's refusal can carry the asker's line
            assert declared["content"]["application/json"]["schema"] == {"$ref": f"#/components/schemas/{body}"}, (method, path)
        assert (declared is not None) == can_fail_validation(op), (method, path)
        seen += declared is not None
    assert seen > 10  # control: the spec carries the operations that answer 422


WRITES = {"post", "put", "patch", "delete"}


def error_body_declared(op: Spec, status: str) -> bool:
    declared = op["responses"].get(status)
    return declared is not None and declared["content"]["application/json"]["schema"] == {"$ref": "#/components/schemas/ErrorBody"}


def test_413_is_declared_on_exactly_the_capped_writes(app_client: TestClient) -> None:
    seen = 0
    for method, path, op in operations(app_client.get("/openapi.json").json()):
        writes = method in WRITES
        assert ("413" in op["responses"]) == writes and error_body_declared(op, "413") == writes, (method, path)
        seen += writes
    assert seen > 5  # control: the spec carries the write operations


def test_403_origin_is_declared_on_exactly_the_api_writes(app_client: TestClient) -> None:
    seen = 0
    for method, path, op in operations(app_client.get("/openapi.json").json()):
        writes = method in WRITES and path.startswith("/api/")
        assert ("403" in op["responses"]) == writes and error_body_declared(op, "403") == writes, (method, path)
        seen += writes
    assert seen > 5  # control: the spec carries the write operations


def test_a_get_with_a_body_over_the_cap_answers_a_declared_status(app_client: TestClient) -> None:
    spec = app_client.get("/openapi.json").json()
    for path in ["/api/saves", "/api/me"]:
        r = app_client.request("GET", path, content="x" * (16 * 1024 + 1))
        assert str(r.status_code) in spec["paths"][path]["get"]["responses"], (path, r.status_code)


def test_a_validation_failure_answers_bad_request(app_client: TestClient) -> None:
    bad: list[tuple[str, str, Any]] = [("GET", "/api/saves/abc", None), ("GET", "/api/saves/abc/state", None),
                                       ("POST", "/api/join", {"nope": 1}), ("POST", "/api/achievements/seen", [])]
    for method, path, body in bad:
        r = app_client.request(method, path, headers=ORIGIN, json=body)
        assert (r.status_code, r.json()) == (422, {"error": "bad_request"}), (method, path)


def test_every_database_operation_declares_503(app_client: TestClient) -> None:
    spec = app_client.get("/openapi.json").json()
    for method, path, op in operations(spec):
        if path != "/healthz" and path != "/api/page-events":
            assert "503" in op["responses"], (method, path)
