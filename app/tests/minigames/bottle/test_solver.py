"""The witch bottle solver: each case's bottles and winners, and each check failing on a case built to break it."""
from typing import Any

from gotobeds_app.minigames.bottle import case_from_data, check_case, fewest_layers, winners
from tests.minigames.bottle.sample import first, first_data, item, lettice, lettice_data


def test_the_samples_have_exactly_the_winning_bottles_the_rules_allow() -> None:
    assert winners(first()) == (("water", "honey"),)
    assert sorted(winners(lettice())) == sorted([
        ("sundew", "water", "braid", "mirror", "honey"),
        ("sundew", "water", "braid", "honey", "mirror"),
        ("sundew", "water", "honey", "braid", "mirror"),
    ])


def test_the_samples_pass() -> None:
    for case in (first(), lettice()):
        check = check_case(case)
        assert check.ok, (case.id, check.failures)
        assert 0 < check.win_share <= 0.4


def test_every_bottle_is_as_tall_as_the_case_allows() -> None:
    assert len(check_case(lettice()).bottles) == 6 * 5 * 4 * 3 * 2


def failures(data: dict[str, Any]) -> tuple[str, ...]:
    return check_case(case_from_data(data)).failures


def test_a_case_no_bottle_answers_fails() -> None:
    data = lettice_data()
    data["items"][5] = item("sundew", "gentle", ingredient="sundew")
    del data["guide"]
    assert failures(data)[0] == "no_winner"


def test_a_case_too_easy_to_guess_fails() -> None:
    data = first_data()
    data["goal"]["gentle"] = False
    data["layers"] = 1
    data["items"].pop()
    del data["guide"]
    assert failures(data) == ("shortcut_guess",)


def test_a_layer_to_spare_fails() -> None:
    data = lettice_data()
    data["layers"] = 6
    assert "layers_to_spare" in failures(data)
    assert fewest_layers(lettice()) == 5


def test_fewest_layers_is_none_when_nothing_answers() -> None:
    data = first_data()
    data["items"][1] = item("honey", "block")
    del data["guide"]
    assert fewest_layers(case_from_data(data)) is None


def test_a_teach_off_every_answer_fails() -> None:
    data = lettice_data()
    data["guide"]["steps"][0]["act"] = {"kind": "add", "item": "salt"}
    assert failures(data) == ("teach_off_path",)


def test_a_guide_whose_seal_does_not_call_fails() -> None:
    data = first_data()
    data["guide"]["steps"][0], data["guide"]["steps"][1] = data["guide"]["steps"][1], data["guide"]["steps"][0]
    assert failures(data) == ("guide_uncalled",)


def test_fewest_layers_counts_a_one_layer_calling() -> None:
    data = first_data()
    data["goal"]["gentle"] = False
    del data["guide"]
    assert fewest_layers(case_from_data(data)) == 1
    assert "layers_to_spare" in failures(data)
