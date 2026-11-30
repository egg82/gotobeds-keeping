"""What counts as a try, who shares a count, and that a refused call changes nothing."""
import pytest

from gotobeds_app.accounts.interface import BadCode, JoinRefused, RateLimited
from gotobeds_app.saves.interface import MAX_SAVES
from tests.limits_contract.helpers import CREATE, GUESS, KINDS, OTHER, Kind, fill, snapshot
from tests.saves_contract.world import World

C = "198.51.100.7"


def join_fails(w: World, code: str, token: str | None = None) -> None:
    with pytest.raises(BadCode):
        w.accounts.join(token, code, C)


def test_every_join_with_a_client_is_a_try_malformed_wrong_and_right_codes_alike(pgw: World):
    host = pgw.accounts.create().account_id
    shown = pgw.accounts.code(host).code
    for bad in ("", "!!", "x" * 500, "ZZZZ-ZZZZ", "AAAA-BBBB"):
        join_fails(pgw, bad)
    assert pgw.accounts.join(None, shown, C).account_id == host  # the sixth
    fill(pgw.accounts, GUESS, C, 3)
    with pytest.raises(BadCode):
        pgw.accounts.join(None, shown, C)  # the used code: the tenth
    with pytest.raises(RateLimited):
        pgw.accounts.join(None, "ZZZZ-ZZZZ", C)


def test_a_join_refused_for_too_many_saves_stays_counted(pgw: World):
    host = pgw.accounts.create()
    guest = pgw.accounts.create()
    for who in (host, guest):
        for _ in range(MAX_SAVES // 2 + 1):
            pgw.saves.create(who.account_id)
    code = pgw.accounts.code(host.account_id).code
    with pytest.raises(JoinRefused):
        pgw.accounts.join(guest.token, code, C)
    fill(pgw.accounts, GUESS, C, GUESS.n - 1)
    with pytest.raises(RateLimited):
        join_fails(pgw, "ZZZZ-ZZZZ")


def test_a_join_with_no_client_counts_nothing_and_neither_does_a_create(pgw: World):
    for kind in KINDS:
        for _ in range(kind.n + 15):
            kind.act(pgw.accounts, None)  # type: ignore[arg-type] -- None is the documented "count nothing"
        fill(pgw.accounts, kind, C)


@pytest.mark.parametrize("kind", KINDS, ids=lambda k: k.name)
def test_a_refused_call_changes_nothing_in_the_database(pgw: World, kind: Kind):
    fill(pgw.accounts, kind, C)
    before = snapshot(pgw.url or "")
    for _ in range(3):
        with pytest.raises(RateLimited):
            kind.act(pgw.accounts, C)
    assert snapshot(pgw.url or "") == before


def test_a_refused_join_is_refused_whatever_the_code_and_leaves_the_code_and_the_saves_alone(pgw: World):
    host, guest = pgw.accounts.create(), pgw.accounts.create()
    sid = pgw.saves.create(guest.account_id).save_id
    fill(pgw.accounts, GUESS, C)
    pgw.clock.advance(GUESS.window - 300)
    code = pgw.accounts.code(host.account_id).code
    before = snapshot(pgw.url or "")
    with pytest.raises(RateLimited) as err:
        pgw.accounts.join(guest.token, code, C)
    assert err.value.scope == "code_guess"
    assert snapshot(pgw.url or "") == before
    assert pgw.accounts.who(guest.token) == guest.account_id
    assert [i.save_id for i in pgw.saves.list(guest.account_id)] == [sid]
    pgw.clock.advance(300)
    assert pgw.accounts.join(guest.token, code, C).moved == 1  # the code was never used up


@pytest.mark.parametrize("kind", KINDS, ids=lambda k: k.name)
def test_clients_do_not_share_a_count(pgw: World, kind: Kind):
    fill(pgw.accounts, kind, "198.51.100.7")
    fill(pgw.accounts, kind, "198.51.100.8")
    with pytest.raises(RateLimited):
        kind.act(pgw.accounts, "198.51.100.7")
    with pytest.raises(RateLimited):
        kind.act(pgw.accounts, "198.51.100.8")
    kind.act(pgw.accounts, "198.51.100.9")


@pytest.mark.parametrize("kind", KINDS, ids=lambda k: k.name)
def test_the_two_kinds_do_not_share_a_count(pgw: World, kind: Kind):
    other = OTHER[kind.name]
    fill(pgw.accounts, kind, C)
    fill(pgw.accounts, other, C)  # a full count of the other kind is still free
    for k in (kind, other):
        with pytest.raises(RateLimited) as err:
            k.act(pgw.accounts, C)
        assert err.value.scope == k.name


SAME = {
    "v6 addresses in one /64": ("2001:db8:1:2::1", "2001:db8:1:2:ffff:ffff:ffff:ffff"),
    "v6 spelled two ways": ("2001:db8::1", "2001:0db8:0:0:0:0:0:2"),
    "v4-mapped and plain v4": ("::ffff:198.51.100.7", "198.51.100.7"),
    "v4-mapped in hex and plain v4": ("::ffff:c633:6407", "198.51.100.7"),
}
APART = {
    "v6 in neighbouring /64s": ("2001:db8:1:2::1", "2001:db8:1:3::1"),
    "v6 differing in the last bit of the /64": ("2001:db8:1:2::1", "2001:db8:1:3::1"),
    "two v4 in one /24": ("198.51.100.7", "198.51.100.8"),
    "two unparseable texts": ("not an address", "not an address 2"),
    "v4-mapped and another v4": ("::ffff:198.51.100.7", "198.51.100.8"),
}


@pytest.mark.parametrize("pair", list(SAME), ids=str)
def test_addresses_naming_one_client_share_a_count(pgw: World, pair: str):
    a, b = SAME[pair]
    fill(pgw.accounts, CREATE, a, 4)
    fill(pgw.accounts, CREATE, b, CREATE.n - 4)
    for who in (a, b):
        with pytest.raises(RateLimited):
            CREATE.act(pgw.accounts, who)


@pytest.mark.parametrize("pair", list(APART), ids=str)
def test_addresses_naming_two_clients_do_not(pgw: World, pair: str):
    a, b = APART[pair]
    fill(pgw.accounts, CREATE, a)
    CREATE.act(pgw.accounts, b)


def test_an_unparseable_address_is_a_client_of_its_own_text_the_empty_string_included(pgw: World):
    for text in ("", "garbage"):
        fill(pgw.accounts, CREATE, text)
        with pytest.raises(RateLimited):
            CREATE.act(pgw.accounts, text)
    CREATE.act(pgw.accounts, "other garbage")
