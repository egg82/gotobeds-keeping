"""How a client is keyed (limits.client_key) and that no raw address is stored."""
import hashlib

import pytest

from gotobeds_app.accounts.limits import client_key
from tests.limits_contract.helpers import CREATE, GUESS, fill, stored_text
from tests.saves_contract.world import World

K = b"k" * 32


def test_the_key_is_deterministic_and_changes_with_the_secret_and_the_address():
    assert client_key(K, "198.51.100.7") == client_key(K, "198.51.100.7")
    assert client_key(b"j" * 32, "198.51.100.7") != client_key(K, "198.51.100.7")
    assert client_key(K, "198.51.100.8") != client_key(K, "198.51.100.7")
    assert isinstance(client_key(K, "198.51.100.7"), bytes)


def test_the_key_does_not_contain_or_plainly_hash_the_address():
    for address in ("198.51.100.7", "2001:db8:1:2::1", "garbage"):
        key = client_key(K, address)
        assert address.encode() not in key
        for algo in (hashlib.sha256, hashlib.md5, hashlib.sha1):
            assert algo(address.encode()).digest() not in key


@pytest.mark.parametrize("a,b", [
    ("2001:db8:1:2::1", "2001:db8:1:2:ffff:ffff:ffff:ffff"),
    ("2001:db8:1:2::", "2001:0DB8:1:2:0:0:0:9"),
    ("::ffff:198.51.100.7", "198.51.100.7"),
    ("::ffff:c633:6407", "198.51.100.7"),
])
def test_addresses_of_one_client_have_one_key(a: str, b: str):
    assert client_key(K, a) == client_key(K, b)


@pytest.mark.parametrize("a,b", [
    ("2001:db8:1:2::1", "2001:db8:1:3::1"),
    ("2001:db8:1:2::1", "2001:db8:2:2::1"),
    ("2001:db8:1:2::1", "2001:db9:1:2::1"),
    ("198.51.100.7", "198.51.100.8"),
    ("::ffff:198.51.100.7", "198.51.100.8"),
    ("garbage", "garbage2"),
    ("", "garbage"),
])
def test_addresses_of_two_clients_have_two_keys(a: str, b: str):
    assert client_key(K, a) != client_key(K, b)


def test_an_unparseable_address_and_the_empty_string_key_as_their_own_text():
    for text in ("", "garbage", "not an address"):
        assert client_key(K, text) == client_key(K, text)
    assert client_key(K, "") != client_key(K, " ")


def test_no_raw_address_is_stored_for_either_kind(pgw: World):
    addresses = ["203.0.113.77", "2001:db8:abcd:1::5", "client-text-xyz"]
    for address in addresses:
        fill(pgw.accounts, CREATE, address, 2)
        fill(pgw.accounts, GUESS, address, 2)
    rows = stored_text(pgw.url or "")
    assert any("new_account" in r for r in rows), "the scan can see the tries table"
    blob = "\n".join(rows)
    for address in addresses:
        needle = address.encode()
        assert address not in blob
        assert needle.hex() not in blob.replace("\\x", "")
        for part in ("203.0.113", "2001:db8:abcd", "xyz"):
            if part in address:
                assert part not in blob
        for algo in (hashlib.sha256, hashlib.md5, hashlib.sha1):
            assert algo(needle).hexdigest() not in blob.replace("\\x", "")
