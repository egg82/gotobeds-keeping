"""The checks on villagers' arrivals (content/arrivals/checks.py): the lines exist, one is in the villager's own voice, and
exactly one brings them in."""
import pytest

from tests.content_contract.build import Data, data, listing, put


def _entering(*ids: str) -> Data:
    d = data()
    for x in d["lines"]:
        if x["id"] in ids:
            x["enters"] = True
    return d


@pytest.mark.parametrize(("arrival", "expected"), [
    (["shop_says", "ann_plain"], []),
    (["shop_says"], [("villagers[0].arrival", "arrival_unvoiced")]),
    (["shop_says", "no_line"], [("villagers[0].arrival[1]", "unknown_id")]),
    (["bo_hi", "shop_says"], [("villagers[0].arrival:bo_hi", "wrong_speaker"), ("villagers[0].arrival", "arrival_unvoiced")]),
])
def test_an_arrival_names_known_lines_and_greets_in_the_villagers_own_voice(arrival: list[str], expected: list[tuple[str, str]]) -> None:
    got = [(w, r) for w, r, _ in listing(put(_entering("shop_says"), ("villagers", 0, "arrival"), arrival))]
    assert got == expected


@pytest.mark.parametrize(("entering", "count"), [((), "0"), (("shop_says", "ann_plain"), "2")])
def test_an_arrival_brings_the_villager_in_exactly_once(entering: tuple[str, ...], count: str) -> None:
    got = listing(put(_entering(*entering), ("villagers", 0, "arrival"), ["shop_says", "ann_plain"]))
    assert got == [("villagers[0].arrival", "arrival_entrances", (count,))]
