"""The forgetting solver: each case's plans, winners and fewest memories, and each check failing on a case built to
break it. The prototype's bundle is the differential: its own solver found these forgettings (brewing table, section 5:
three at cost 3 losing the skating, one at cost 4 keeping it), counted here without its no-op plans that wet moss."""
from typing import Any

from gotobeds_app.minigames.forget import Plan, case_from_data, check_case, fewest_memories, plans, reading, winners
from tests.minigames.forget.sample import bundle, bundle_data, first, first_data, herb, tie


def test_every_plan_is_a_light_a_wetting_and_a_cut() -> None:
    assert len(plans(first())) == 3 * 3 * 3
    assert len(plans(bundle())) == 7 * 7 * 10


def test_the_prototypes_forgettings_are_found() -> None:
    burns = {tuple(sorted(reading(bundle(), p).burnt)) for p in winners(bundle())}
    assert burns == {("door", "knock", "skate"), ("coat", "door", "dyke", "knock"), ("door", "dyke", "knock", "skate"),
                     ("coat", "door", "knock", "skate"), ("coat", "door", "dyke", "knock", "skate")}
    kept = [p for p in winners(bundle()) if reading(bundle(), p).verdict == "wish_kept"]
    assert kept == [Plan("door", "skate", "door_son")]


def test_the_fewest_memories_is_the_cheapest_winner() -> None:
    assert fewest_memories(first()) == 1
    assert fewest_memories(bundle()) == 3


def test_the_samples_pass() -> None:
    for case in (first(), bundle()):
        check = check_case(case)
        assert check.ok, (case.id, check.failures)
        assert 0 < check.win_share <= 0.4


def failures(data: dict[str, Any]) -> tuple[str, ...]:
    return check_case(case_from_data(data)).failures


def test_a_bundle_nothing_forgets_fails() -> None:
    # Three herbs to spare tied to the one to burn: one wetting and one cut can stop only two of them.
    data = {"id": "hard", "herbs": [herb("door", "reed", 0), herb("a", "reed", 1), herb("b", "reed", 2), herb("c", "reed", 3)],
            "ties": [tie("door", "a"), tie("door", "b"), tie("door", "c")], "burn": ["door"], "spare": ["a", "b", "c"],
            "outcomes": {"done": "o"}}
    assert failures(data) == ("no_winner",)


def test_a_bundle_most_plans_forget_fails() -> None:
    data = {"id": "easy", "herbs": [herb("a", "reed", 0), herb("b", "reed", 1)], "ties": [tie("a", "b")], "burn": ["a"],
            "spare": [], "outcomes": {"done": "o"}}
    assert failures(data) == ("shortcut_guess",)


def test_a_verdict_no_winner_reaches_fails() -> None:
    # The cup catches only from the moss, so it burns only when lit itself, and then the door is left: no forgetting
    # can lose the wish.
    data = {"id": "wish", "herbs": [herb("door", "reed", 0), herb("wed", "moss", 1), herb("cup", "myrtle", 2, catches_from="wed")],
            "ties": [tie("door", "wed"), tie("wed", "cup")], "burn": ["door"], "spare": [], "wish": "cup",
            "outcomes": {"wish_kept": "kept", "wish_lost": "lost"}}
    assert failures(data) == ("unreachable_outcome",)


def test_winners_that_name_one_outcome_fail() -> None:
    data = bundle_data()
    data["outcomes"] = {"wish_kept": "same", "wish_lost": "same"}
    assert failures(data) == ("same_outcome",)


def test_a_guide_that_burns_more_than_it_must_fails() -> None:
    # With a cup tied to the door, the guide (light the door, wet her boy) burns the cup too: two memories, where
    # wetting the cup and cutting her boy's tie costs one.
    data = first_data()
    data["herbs"].append(herb("cup", "reed", 3))
    data["ties"].append(tie("door", "cup"))
    data["burn"] = ["door"]
    data["guide"]["steps"][1]["act"] = {"kind": "wet", "herb": "son"}
    assert failures(data) == ("guide_dearer",)
