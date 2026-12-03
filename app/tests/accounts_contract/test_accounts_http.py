"""The account routes over HTTP: the session cookie, the Origin check, transfer codes and joining."""
import logging
import re
from collections.abc import Callable

import pytest
from fastapi.testclient import TestClient

W = {"Origin": "https://testserver"}
Maker = Callable[[int], TestClient]


def begin(client: TestClient, saves: int = 1) -> list[int]:
    return [client.post("/api/saves", headers=W).json()["save_id"] for _ in range(saves)]


def test_the_session_cookie_is_http_only_secure_and_lax(make_client: Maker):
    response = make_client(1).post("/api/saves", headers=W)
    cookies = [c for c in response.headers.get_list("set-cookie") if c.startswith("__Host-gotobeds_session=")]
    assert len(cookies) == 1
    attrs = cookies[0].lower()
    assert "httponly" in attrs and "secure" in attrs and "samesite=lax" in attrs


def test_a_write_without_a_same_host_https_origin_is_a_403_that_changes_nothing(make_client: Maker):
    client = make_client(1)
    for headers in ({}, {"Origin": "https://evil.example"}, {"Origin": "http://testserver"}):
        response = client.post("/api/saves", headers=headers)
        assert (response.status_code, response.json()) == (403, {"error": "origin"}), headers
        assert not response.headers.get_list("set-cookie")
    assert client.get("/api/me").json() == {"account": False}
    assert client.post("/api/transfer-code").status_code == 403
    assert client.post("/api/join", json={"code": "AAAA-BBBB"}).status_code == 403


def test_a_transfer_code_needs_a_session_and_shows_its_ttl(make_client: Maker):
    client = make_client(1)
    refused = client.post("/api/transfer-code", headers=W)
    assert (refused.status_code, refused.json()) == (401, {"error": "no_session"})
    begin(client)
    issued = client.post("/api/transfer-code", headers=W)
    assert issued.status_code == 200
    body = issued.json()
    assert set(body) == {"code", "expires_in_s"} and body["expires_in_s"] == 600
    assert re.fullmatch(r"[A-Z0-9]{4}-[A-Z0-9]{4}", body["code"])


def test_join_moves_the_browsers_saves_to_the_codes_account(make_client: Maker):
    host, guest = make_client(1), make_client(1)
    host_ids, guest_ids = begin(host), begin(guest, 2)
    code = host.post("/api/transfer-code", headers=W).json()["code"]
    joined = guest.post("/api/join", json={"code": code}, headers=W)
    assert (joined.status_code, joined.json()) == (200, {"moved": 2})
    for browser in (host, guest):
        assert sorted(s["save_id"] for s in browser.get("/api/saves").json()["saves"]) == sorted(host_ids + guest_ids)
    assert guest.post("/api/join", json={"code": code}, headers=W).status_code == 400


def test_a_browser_with_no_session_can_join_and_is_then_signed_in(make_client: Maker):
    host, newcomer = make_client(1), make_client(1)
    ids = begin(host, 2)
    code = host.post("/api/transfer-code", headers=W).json()["code"]
    joined = newcomer.post("/api/join", json={"code": code.lower()}, headers=W)
    assert (joined.status_code, joined.json()) == (200, {"moved": 0})
    assert newcomer.get("/api/me").json() == {"account": True}
    assert [s["save_id"] for s in newcomer.get("/api/saves").json()["saves"]] == ids


def test_a_bad_code_is_a_400_and_a_join_past_the_cap_is_a_409(make_client: Maker):
    host, guest = make_client(1), make_client(1)
    begin(host, 3)
    guest_ids = begin(guest, 3)
    bad = guest.post("/api/join", json={"code": "ZZZZ-ZZZZ"}, headers=W)
    assert (bad.status_code, bad.json()) == (400, {"error": "bad_code"})
    code = host.post("/api/transfer-code", headers=W).json()["code"]
    refused = guest.post("/api/join", json={"code": code}, headers=W)
    assert (refused.status_code, refused.json()) == (409, {"error": "join_refused"})
    assert [s["save_id"] for s in guest.get("/api/saves").json()["saves"]] == guest_ids
    assert len(host.get("/api/saves").json()["saves"]) == 3


def made_token(client: TestClient) -> tuple[str, int]:
    """A new account's session token and its first save, read off the Set-Cookie the first game answers with."""
    response = client.post("/api/saves", headers=W)
    return response.headers["set-cookie"].split(";", 1)[0].split("=", 1)[1], response.json()["save_id"]


def test_a_same_named_cookie_from_a_sibling_subdomain_cannot_switch_accounts(make_client: Maker):
    victim, attacker = made_token(make_client(1)), made_token(make_client(1))
    tossed = make_client(1).get("/api/saves", headers={
        "Cookie": f"__Host-gotobeds_session={victim[0]}; gotobeds_session={attacker[0]}"})
    assert [s["save_id"] for s in tossed.json()["saves"]] == [victim[1]]
    assert tossed.headers.get_list("set-cookie") == [tossed.headers["set-cookie"]]
    assert tossed.headers["set-cookie"].startswith(f"__Host-gotobeds_session={victim[0]};")


def test_a_session_under_the_old_name_moves_to_the_host_only_name(make_client: Maker):
    token, save_id = made_token(make_client(1))
    moved = make_client(1).get("/api/saves", headers={"Cookie": f"gotobeds_session={token}"})
    assert [s["save_id"] for s in moved.json()["saves"]] == [save_id]
    new, old = sorted(moved.headers.get_list("set-cookie"))
    assert new.startswith(f"__Host-gotobeds_session={token};")
    assert all(a in new.lower() for a in ("httponly", "secure", "samesite=lax", "path=/", f"max-age={400 * 24 * 3600}"))
    assert old.startswith("gotobeds_session=") and "max-age=0" in old.lower() and "path=/" in old.lower()
    assert "domain" not in old.lower()
    after = make_client(1).get("/api/saves", headers={"Cookie": f"__Host-gotobeds_session={token}"})
    assert [s["save_id"] for s in after.json()["saves"]] == [save_id]


def moved_lines(caplog: pytest.LogCaptureFixture) -> list[dict[str, object]]:
    return [dict(getattr(r, "fields", {})) for r in caplog.records if r.getMessage() == "session.cookie_moved"]


def test_a_move_to_the_host_only_name_is_logged_by_account_tag_never_token(make_client: Maker,
                                                                           caplog: pytest.LogCaptureFixture):
    caplog.set_level(logging.INFO)
    token, _ = made_token(make_client(1))
    stays = make_client(1).get("/api/saves", headers={"Cookie": f"__Host-gotobeds_session={token}"})
    assert stays.status_code == 200 and moved_lines(caplog) == []  # control: a session already moved logs no move
    make_client(1).get("/api/saves", headers={"Cookie": f"gotobeds_session={token}"})
    [line] = moved_lines(caplog)
    assert line["new"] == "absent" and isinstance(line["account"], str) and len(line["account"]) == 8
    assert token not in "\n".join(f"{r.getMessage()} {getattr(r, 'fields', '')}" for r in caplog.records)


def test_an_old_name_session_wins_over_a_host_only_cookie_that_names_none(make_client: Maker,
                                                                          caplog: pytest.LogCaptureFixture):
    caplog.set_level(logging.INFO)
    token, save_id = made_token(make_client(1))
    both = {"Cookie": f"__Host-gotobeds_session=no-such-session; gotobeds_session={token}"}
    found = make_client(1).get("/api/saves", headers=both)
    assert [s["save_id"] for s in found.json()["saves"]] == [save_id]
    new, old = sorted(found.headers.get_list("set-cookie"))
    assert new.startswith(f"__Host-gotobeds_session={token};")
    assert old.startswith("gotobeds_session=") and "max-age=0" in old.lower()
    assert [line["new"] for line in moved_lines(caplog)] == ["dead"]
    assert make_client(1).post("/api/saves", headers={**W, **both}).status_code == 201
    listed = make_client(1).get("/api/saves", headers={"Cookie": f"__Host-gotobeds_session={token}"}).json()["saves"]
    assert save_id in [s["save_id"] for s in listed] and len(listed) == 2  # the new game went to the old account
