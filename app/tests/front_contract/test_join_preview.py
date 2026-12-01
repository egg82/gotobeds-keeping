"""The join preview: what a join would move, from the same checks, changing nothing."""
from tests.front_contract.browsers import W, Maker, code_of, ids, join, preview, saves, with_saves


def test_here_and_there_list_what_a_join_then_moves(make_client: Maker):
    there = with_saves(make_client, 2)
    here = with_saves(make_client, 3)
    code = code_of(there)
    seen = preview(here, code)
    assert seen.status_code == 200
    body = seen.json()
    assert body["same_account"] is False and body["max_saves"] == 5
    assert body["here"] == saves(here)
    assert [s["save_id"] for s in body["there"]] == ids(there)
    assert len(body["here"]) == join(here, code).json()["moved"] == 3
    assert ids(there) == [s["save_id"] for s in body["there"]] + [s["save_id"] for s in body["here"]]


def test_the_preview_uses_nothing_and_the_code_still_joins(make_client: Maker):
    there = with_saves(make_client, 1)
    here = with_saves(make_client, 1)
    code = code_of(there)
    before = (saves(here), saves(there))
    for _ in range(3):
        assert preview(here, code).status_code == 200
    assert (saves(here), saves(there)) == before
    assert join(here, code).json() == {"moved": 1}
    assert len(saves(there)) == 2


def test_a_preview_after_the_join_finds_the_code_used(make_client: Maker):
    there = with_saves(make_client, 1)
    here = with_saves(make_client, 1)
    code = code_of(there)
    assert join(here, code).status_code == 200
    gone = preview(with_saves(make_client, 1), code)
    assert (gone.status_code, gone.json()) == (400, {"error": "bad_code"})


def test_a_bad_code_has_the_answer_join_gives(make_client: Maker):
    here = with_saves(make_client, 1)
    for code in ("AAAA-BBBB", "", "not a code at all"):
        a, b = preview(here, code), join(here, code)
        assert (a.status_code, a.json()) == (b.status_code, b.json()) == (400, {"error": "bad_code"})


def test_an_old_code_has_the_answer_join_gives(make_client: Maker):
    there = with_saves(make_client, 1)
    old = code_of(there)
    code_of(there)
    here = with_saves(make_client, 1)
    a = preview(here, old)
    assert (a.status_code, a.json()) == (400, {"error": "bad_code"})


def test_too_many_saves_is_a_409_like_join_and_the_code_stays_usable(make_client: Maker):
    there = with_saves(make_client, 3)
    here = with_saves(make_client, 3)
    code = code_of(there)
    seen, joined = preview(here, code), join(here, code)
    assert (seen.status_code, seen.json()) == (joined.status_code, joined.json()) == (409, {"error": "join_refused"})
    assert len(saves(here)) == 3 and len(saves(there)) == 3
    for save_id in ids(here)[:1]:
        assert here.delete(f"/api/saves/{save_id}", headers=W).status_code == 204
    assert preview(here, code).status_code == 200
    assert join(here, code).json() == {"moved": 2}


def test_exactly_the_cap_together_is_allowed(make_client: Maker):
    there = with_saves(make_client, 2)
    here = with_saves(make_client, 3)
    assert preview(here, code_of(there)).status_code == 200


def test_a_browser_with_no_session_has_nothing_here_and_gets_no_session(make_client: Maker):
    there = with_saves(make_client, 2)
    code = code_of(there)
    stranger = make_client(1)
    seen = preview(stranger, code)
    assert seen.status_code == 200
    assert seen.json()["here"] == [] and len(seen.json()["there"]) == 2
    assert not seen.headers.get_list("set-cookie")
    assert stranger.get("/api/me").json() == {"account": False}
    assert join(stranger, code).json() == {"moved": 0}
    assert stranger.get("/api/me").json() == {"account": True}
    assert ids(stranger) == ids(there)


def test_previewing_your_own_code_is_allowed_and_says_so(make_client: Maker):
    browser = with_saves(make_client, 3)  # twice this count would pass the cap: the same account is not added to itself
    code = code_of(browser)
    seen = preview(browser, code)
    assert seen.status_code == 200
    body = seen.json()
    assert body["same_account"] is True
    assert len(body["here"]) == join(browser, code).json()["moved"]  # what a join then moves: nothing
    assert body["there"] == saves(browser)


def test_joining_your_own_code_moves_nothing_and_uses_it(make_client: Maker):
    browser = with_saves(make_client, 2)
    code = code_of(browser)
    assert join(browser, code).json() == {"moved": 0}
    assert len(saves(browser)) == 2
    assert join(with_saves(make_client, 1), code).status_code == 400
