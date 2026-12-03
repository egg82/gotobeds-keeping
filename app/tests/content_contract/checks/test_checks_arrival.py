"""The checks on villagers' arrivals (content/arrivals/checks.py): the lines exist, and one is in the villager's own voice."""
import pytest

from tests.content_contract.build import data, listing, put


@pytest.mark.parametrize(("arrival", "expected"), [
    (["shop_says", "ann_plain"], []),
    (["shop_says"], [("villagers[0].arrival", "arrival_unvoiced")]),
    (["shop_says", "no_line"], [("villagers[0].arrival[1]", "unknown_id")]),
    (["bo_hi"], [("villagers[0].arrival:bo_hi", "wrong_speaker"), ("villagers[0].arrival", "arrival_unvoiced")]),
])
def test_an_arrival_names_known_lines_and_greets_in_the_villagers_own_voice(arrival: list[str], expected: list[tuple[str, str]]) -> None:
    got = [(w, r) for w, r, _ in listing(put(data(), ("villagers", 0, "arrival"), arrival))]
    assert got == expected
