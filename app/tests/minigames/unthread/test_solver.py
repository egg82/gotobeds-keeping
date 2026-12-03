"""The releasing solver: each case's plans and winners, and each check failing on a case built to break it. The
mock-up's three rings are the differential: its own solver found exactly these winning orders."""
from dataclasses import replace
from typing import Any

from gotobeds_app.minigames.ring.unthread import case_from_data, check_case, one_tap, plans, winners
from tests.minigames.unthread.sample import (charm, first, first_data, maud, one_set_two_orders, practice, practice_data,
                                             two_sets)


def test_the_mock_ups_rings_have_the_winners_its_solver_found() -> None:
    assert winners(first()) == (("lead",),)
    assert winners(practice()) == (("lead", "grass"),)
    assert winners(maud()) == (("lead", "button", "abner"),)


def test_every_plan_runs_until_no_take_is_allowed() -> None:
    assert sorted(plans(first())) == sorted((c,) for c in ("thread", "brass", "grass", "lead", "feather"))
    assert len(plans(maud())) == 48


def test_the_samples_pass() -> None:
    for case in (first(), practice(), maud()):
        check = check_case(case)
        assert check.ok, (case.id, check.failures)
        assert 0 < check.win_share <= 0.4


def failures(data: dict[str, Any]) -> tuple[str, ...]:
    return check_case(case_from_data(data)).failures


def test_a_subject_unheld_at_the_start_fails() -> None:
    data = practice_data()
    data["charms"][1] = charm("brass", "lead")
    assert failures(data)[0] == "start_unheld"


def test_a_case_nothing_releases_fails() -> None:
    data = first_data()
    del data["guide"]
    data["charms"][4] = charm("feather", "hold")
    assert failures(data) == ("no_winner",)


def test_a_case_most_plans_release_fails() -> None:
    data = {"id": "easy", "charms": [charm("thread", "name", names="d"), charm("brass", "hold"), charm("feather", "free"),
                                     charm("bit", "hold")],
            "subjects": [{"id": "d", "name": "D"}], "frees": ["d"], "hours": 1, "outcome": "o"}
    assert failures(data) == ("shortcut_guess",)  # either hold off lets the feather free it: half the plans


def test_an_hour_to_spare_fails() -> None:
    data = first_data()
    data["hours"] = 2
    assert failures(data) == ("hours_to_spare",)


def test_an_unsound_guide_fails_the_case() -> None:
    data = first_data()
    data["guide"]["steps"][0]["act"] = {"kind": "take", "charm": "thread"}
    assert failures(data) == ("guide_unreleased",)


def test_one_winning_set_plays_in_one_tap() -> None:
    check = check_case(practice())
    assert (len(check.winners), check.sets) == (1, 1)
    assert one_tap(practice()) == ("lead", "grass")


def test_two_winning_sets_play_the_minigame() -> None:
    assert check_case(two_sets()).sets == 2
    assert one_tap(two_sets()) is None


def test_one_set_taken_in_two_orders_counts_once() -> None:
    check = check_case(one_set_two_orders())
    assert sorted(check.winners) == [("grass", "sedge"), ("sedge", "grass")]
    assert check.sets == 1
    assert one_tap(one_set_two_orders()) in check.winners


def test_a_guided_first_plays_the_minigame_at_one_winning_set() -> None:
    assert first().guide is not None and check_case(first()).sets == 1
    assert one_tap(first()) is None
    assert one_tap(replace(first(), guide=None)) == ("lead",)
