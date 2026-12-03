"""A route answers only the statuses it declares, and declares only the ones it can answer (api/errors.py, the specs'
`responses`): a failover on a case route is replayed, a validation failure is the API's own `{"error": "bad_request"}`,
and a save id outside bigint is a missing save."""
import psycopg
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import event

ORIGIN = {"origin": "https://testserver"}
CASE_ROUTES = ["/api/cases/nope", "/api/threadings/nope", "/api/callings/nope", "/api/forgettings/nope"]
OUT_OF_RANGE = [2**63, 2**64, 10**30, -(2**63) - 1]
SAVE_ROUTES = [("GET", ""), ("GET", "/state"), ("GET", "/schedule"), ("GET", "/grimoire"), ("GET", "/waitable"),
               ("GET", "/end-slot-preview"), ("DELETE", ""), ("POST", "/commands")]


def fail_reads(client: TestClient, times: int) -> object:
    """Makes the next `times` SQL statements raise a read-only failover; returns the listener to remove."""
    engine = client.app.state.services.accounts._engine  # type: ignore[attr-defined]
    left = [times]

    def fail(conn, cursor, stmt, params, context, many):  # noqa: ANN001
        if left[0]:
            left[0] -= 1
            raise psycopg.errors.ReadOnlySqlTransaction("read-only")

    event.listen(engine, "before_cursor_execute", fail)
    return lambda: event.remove(engine, "before_cursor_execute", fail)


@pytest.mark.xfail(strict=True, reason="case routes are not ReplayRoutes")
@pytest.mark.parametrize("path", CASE_ROUTES)
def test_a_failover_on_a_case_route_is_replayed_once(app_client: TestClient, path: str) -> None:
    assert app_client.post("/api/saves", headers=ORIGIN).status_code == 201
    undo = fail_reads(app_client, 1)
    try:
        replayed = app_client.get(path)
    finally:
        undo()  # type: ignore[operator]
    assert replayed.status_code == 404 and replayed.json() == {"error": "not_found"}


@pytest.mark.parametrize("path", CASE_ROUTES)
def test_a_second_failover_on_a_case_route_answers_503(app_client: TestClient, path: str) -> None:
    assert app_client.post("/api/saves", headers=ORIGIN).status_code == 201
    undo = fail_reads(app_client, 2)
    try:
        refused = app_client.get(path)
    finally:
        undo()  # type: ignore[operator]
    assert refused.status_code == 503 and refused.json() == {"error": "save_unavailable"}
    assert refused.headers["retry-after"] == "5"


@pytest.mark.xfail(strict=True, reason="an id outside bigint answers 500")
@pytest.mark.parametrize("save_id", OUT_OF_RANGE)
@pytest.mark.parametrize(("method", "suffix"), SAVE_ROUTES)
def test_a_save_id_outside_bigint_is_a_missing_save(app_client: TestClient, method: str, suffix: str, save_id: int) -> None:
    assert app_client.post("/api/saves", headers=ORIGIN).status_code == 201
    kw = {"json": {"after": 0, "kind": "wait", "payload": {}}} if method == "POST" else {}
    missing = app_client.request(method, f"/api/saves/{2**63 - 1}{suffix}", headers=ORIGIN, **kw)
    answer = app_client.request(method, f"/api/saves/{save_id}{suffix}", headers=ORIGIN, **kw)
    assert (answer.status_code, answer.json()) == (missing.status_code, missing.json()) == (404, {"error": "not_found"})


def operations(spec: dict) -> list[tuple[str, str, dict]]:
    return [(m, p, o) for p, ops in spec["paths"].items() for m, o in ops.items()]


def can_fail_validation(spec_op: dict) -> bool:
    params = spec_op.get("parameters", [])
    return "requestBody" in spec_op or any(p["in"] != "path" or p["schema"].get("type") != "string" for p in params)


@pytest.mark.xfail(strict=True, reason="the spec documents FastAPI's HTTPValidationError")
def test_422_is_the_apis_error_body_on_exactly_the_operations_that_can_fail_validation(app_client: TestClient) -> None:
    spec = app_client.get("/openapi.json").json()
    assert "HTTPValidationError" not in spec["components"]["schemas"]
    seen = 0
    for method, path, op in operations(spec):
        declared = op["responses"].get("422")
        if declared is not None:
            assert declared["content"]["application/json"]["schema"] == {"$ref": "#/components/schemas/ErrorBody"}, (method, path)
        assert (declared is not None) == can_fail_validation(op), (method, path)
        seen += declared is not None
    assert seen > 10  # control: the spec carries the operations that answer 422


def test_a_validation_failure_answers_bad_request(app_client: TestClient) -> None:
    for method, path, kw in [("GET", "/api/saves/abc", {}), ("GET", "/api/saves/abc/state", {}),
                             ("POST", "/api/join", {"json": {"nope": 1}}), ("POST", "/api/achievements/seen", {"json": []})]:
        r = app_client.request(method, path, headers=ORIGIN, **kw)
        assert (r.status_code, r.json()) == (422, {"error": "bad_request"}), (method, path)


@pytest.mark.xfail(strict=True, reason="the case operations declare no 503")
def test_every_database_operation_declares_503(app_client: TestClient) -> None:
    spec = app_client.get("/openapi.json").json()
    for method, path, op in operations(spec):
        if path != "/healthz" and path != "/api/page-events":
            assert "503" in op["responses"], (method, path)
