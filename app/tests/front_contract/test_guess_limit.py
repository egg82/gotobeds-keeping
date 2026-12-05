"""Every preview is a code guess: the preview counts against the client exactly where a join would.

The security property of the preview: it must not be a free way to test codes. Every browser here shares one test
address, so they share one count."""
from tests.front_contract.browsers import Maker, at_address, code_of, join, preview, with_saves
from gotobeds_app.accounts.interface import GUESS_WINDOW_S, GUESSES_PER_CLIENT

BAD = "AAAA-BBBB"


def refused(status: int, body: object) -> bool:
    return status == 429 and body == {"error": "rate_limited"}


def test_previews_alone_run_out_exactly_at_the_limit(make_client: Maker):
    browser = with_saves(make_client, 1)
    for n in range(GUESSES_PER_CLIENT):
        answer = preview(browser, BAD)
        assert (answer.status_code, answer.json()) == (400, {"error": "bad_code"}), n
    last = preview(browser, BAD)
    assert refused(last.status_code, last.json())
    assert 1 <= int(last.headers["retry-after"]) <= GUESS_WINDOW_S


def test_previews_with_the_right_code_count_and_then_even_the_right_code_is_refused(make_client: Maker):
    there = with_saves(make_client, 1)
    here = with_saves(make_client, 1)
    code = code_of(there)
    for _ in range(GUESSES_PER_CLIENT):
        assert preview(here, code).status_code == 200
    assert refused(preview(here, code).status_code, preview(here, code).json())
    assert refused(join(here, code).status_code, join(here, code).json())
    assert len(there.get("/api/saves").json()["saves"]) == 1


def test_previews_and_joins_share_one_count_whatever_the_order(make_client: Maker):
    browser = with_saves(make_client, 1)
    for n in range(GUESSES_PER_CLIENT):
        answer = preview(browser, BAD) if n % 2 else join(browser, BAD)
        assert answer.status_code == 400, n
    assert preview(browser, BAD).status_code == 429
    assert join(browser, BAD).status_code == 429


def test_previews_use_up_the_joins_allowance(make_client: Maker):
    there = with_saves(make_client, 1)
    here = with_saves(make_client, 1)
    code = code_of(there)
    for _ in range(GUESSES_PER_CLIENT - 1):
        assert preview(here, BAD).status_code == 400
    assert join(here, code).status_code == 200  # the tenth try, a join, still counts and still works


def test_one_join_less_than_the_limit_of_previews_leaves_exactly_one_try(make_client: Maker):
    there = with_saves(make_client, 1)
    here = with_saves(make_client, 1)
    code = code_of(there)
    for _ in range(GUESSES_PER_CLIENT - 1):
        assert preview(here, BAD).status_code == 400
    assert preview(here, code).status_code == 200
    assert join(here, code).status_code == 429


def test_joins_use_up_the_previews_allowance(make_client: Maker):
    there = with_saves(make_client, 1)
    here = with_saves(make_client, 1)
    code = code_of(there)
    for _ in range(GUESSES_PER_CLIENT):
        assert join(here, BAD).status_code == 400
    assert preview(here, code).status_code == 429


def test_a_preview_that_ends_in_join_refused_still_counts(make_client: Maker):
    there = with_saves(make_client, 3)
    here = with_saves(make_client, 3)
    code = code_of(there)
    for _ in range(GUESSES_PER_CLIENT):
        answer = preview(here, code)
        assert (answer.status_code, answer.json()) == (409, {"error": "join_refused"})
    assert preview(here, code).status_code == 429


def test_a_preview_by_a_browser_with_no_session_counts(make_client: Maker):
    stranger = make_client(1)
    for _ in range(GUESSES_PER_CLIENT):
        assert preview(stranger, BAD).status_code == 400
    assert preview(stranger, BAD).status_code == 429


def test_a_preview_of_your_own_code_counts(make_client: Maker):
    browser = with_saves(make_client, 1)
    code = code_of(browser)
    for _ in range(GUESSES_PER_CLIENT):
        assert preview(browser, code).status_code == 200
    assert preview(browser, code).status_code == 429


def test_a_refused_preview_is_not_a_bad_code_and_does_not_reveal_the_code(make_client: Maker):
    there = with_saves(make_client, 1)
    here = with_saves(make_client, 1)
    code = code_of(there)
    for _ in range(GUESSES_PER_CLIENT):
        preview(here, BAD)
    right, wrong = preview(here, code), preview(here, BAD)
    assert (right.status_code, right.json()) == (wrong.status_code, wrong.json()) == (429, {"error": "rate_limited"})


def test_the_count_belongs_to_the_client_not_the_browser_or_the_code(make_client: Maker):
    first = with_saves(make_client, 1)
    second = with_saves(make_client, 1)
    for _ in range(GUESSES_PER_CLIENT // 2):
        preview(first, BAD)
    for _ in range(GUESSES_PER_CLIENT - GUESSES_PER_CLIENT // 2):
        preview(second, BAD)
    assert preview(first, BAD).status_code == 429
    assert preview(second, BAD).status_code == 429


def test_the_published_numbers_are_ten_guesses_an_hour():
    """docs/decisions/account.md, "The account is the browser": ten code guesses an hour and ten codes an hour."""
    assert (GUESSES_PER_CLIENT, GUESS_WINDOW_S) == (10, 3600)


def test_a_malformed_code_is_a_guess_too_for_a_preview_and_for_a_join(make_client: Maker):
    browser = with_saves(make_client, 1)
    for n in range(GUESSES_PER_CLIENT):
        answer = preview(browser, ("", "x", "AAAA", "AAAA-BBBB-CCCC", "AAAA-BBB!")[n % 5])
        assert (answer.status_code, answer.json()) == (400, {"error": "bad_code"}), n
    assert preview(browser, "").status_code == 429
    assert join(browser, "").status_code == 429


def test_malformed_previews_use_up_the_joins_allowance(make_client: Maker):
    there = with_saves(make_client, 1)
    here = with_saves(make_client, 1)
    code = code_of(there)
    for _ in range(GUESSES_PER_CLIENT):
        assert preview(here, "").status_code == 400
    assert join(here, code).status_code == 429


def test_another_address_has_its_own_guesses(make_client: Maker):
    with_saves(make_client, 1)
    with at_address("198.51.100.7") as first, at_address("198.51.100.8") as second:
        for _ in range(GUESSES_PER_CLIENT):
            assert preview(first, BAD).status_code == 400
        assert preview(first, BAD).status_code == 429
        assert preview(second, BAD).status_code == 400


def test_one_ipv6_prefix_is_one_client_and_a_mapped_ipv4_is_that_ipv4(make_client: Maker):
    with_saves(make_client, 1)
    with (at_address("2001:db8:0:1::1") as a, at_address("2001:db8:0:1:ffff::2") as same_prefix,
          at_address("2001:db8:0:2::1") as other_prefix, at_address("203.0.113.5") as v4,
          at_address("::ffff:203.0.113.5") as mapped):
        for _ in range(GUESSES_PER_CLIENT):
            assert preview(a, BAD).status_code == 400
        assert preview(same_prefix, BAD).status_code == 429
        assert preview(other_prefix, BAD).status_code == 400
        for _ in range(GUESSES_PER_CLIENT):
            assert preview(v4, BAD).status_code == 400
        assert preview(mapped, BAD).status_code == 429
