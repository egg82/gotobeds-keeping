"""One live code per account, and the per-account limit on making codes."""
from gotobeds_app.accounts.interface import CODE_TTL_S, CODE_WINDOW_S, CODES_PER_ACCOUNT
from tests.front_contract.browsers import W, Maker, code_of, join, saves, with_saves


def test_a_new_code_ends_the_old_one(make_client: Maker):
    there = with_saves(make_client, 1)
    old = code_of(there)
    new = code_of(there)
    assert new != old
    assert join(with_saves(make_client, 1), old).json() == {"error": "bad_code"}
    assert join(with_saves(make_client, 1), new).json() == {"moved": 1}


def test_a_code_says_how_long_it_lives(make_client: Maker):
    there = with_saves(make_client, 1)
    made = there.post("/api/transfer-code", headers=W)
    assert made.json()["expires_in_s"] == CODE_TTL_S


def test_a_code_is_good_once(make_client: Maker):
    there = with_saves(make_client, 1)
    code = code_of(there)
    assert join(with_saves(make_client, 1), code).status_code == 200
    assert join(with_saves(make_client, 1), code).status_code == 400


def test_a_code_needs_a_session(make_client: Maker):
    assert make_client(1).post("/api/transfer-code", headers=W).status_code == 401


def test_codes_past_the_limit_are_429_with_retry_after_and_the_live_code_still_works(make_client: Maker):
    there = with_saves(make_client, 1)
    live = ""
    for _ in range(CODES_PER_ACCOUNT):
        live = code_of(there)
    refused = there.post("/api/transfer-code", headers=W)
    assert (refused.status_code, refused.json()) == (429, {"error": "rate_limited"})
    assert 1 <= int(refused.headers["retry-after"]) <= CODE_WINDOW_S
    assert there.post("/api/transfer-code", headers=W).status_code == 429
    here = with_saves(make_client, 1)
    assert join(here, live).json() == {"moved": 1}
    assert len(saves(there)) == 2


def test_the_limit_counts_codes_per_account_not_per_client(make_client: Maker):
    busy = with_saves(make_client, 1)
    for _ in range(CODES_PER_ACCOUNT):
        code_of(busy)
    assert busy.post("/api/transfer-code", headers=W).status_code == 429
    other = with_saves(make_client, 1)
    assert other.post("/api/transfer-code", headers=W).status_code == 200


def test_a_refused_code_leaves_the_account_able_to_play_and_save(make_client: Maker):
    there = with_saves(make_client, 1)
    for _ in range(CODES_PER_ACCOUNT + 1):
        there.post("/api/transfer-code", headers=W)
    assert there.post("/api/saves", headers=W).status_code == 201


def test_the_published_numbers_are_ten_codes_an_hour_good_for_ten_minutes():
    assert (CODES_PER_ACCOUNT, CODE_WINDOW_S, CODE_TTL_S) == (10, 3600, 600)
