"""The forgetting case format refuses what the rules could not price or play, and the guided First allows one action per
step and is checked against the rules."""
from typing import Any

import pytest

from gotobeds_app.minigames.forget import (CaseFormatError, Commit, Cut, Light, Plan, allowed, case_from_data,
                                           check_case, current_step)
from tests.minigames.forget.sample import bundle_data, first, first_data, herb, tie


def refused(data: dict[str, Any]) -> tuple[str, str]:
    with pytest.raises(CaseFormatError) as e:
        case_from_data(data)
    return e.value.where, e.value.reason


def test_a_herb_that_can_burn_must_be_a_memory() -> None:
    data = first_data()
    del data["herbs"][1]["memory"]
    assert refused(data) == ("herbs[1].memory", "not_a_memory")


def test_moss_may_hold_a_memory_or_none() -> None:
    data = first_data()
    data["herbs"][0]["memory"] = "her wedding day"
    assert case_from_data(data).herb("wed").memory == "her wedding day"
    assert first().herb("wed").memory is None


def test_moss_cannot_be_what_burns_or_the_wish() -> None:
    data = first_data()
    data["burn"] = ["wed"]
    assert refused(data) == ("burn[0]", "never_burns")
    data = bundle_data()
    data["wish"] = "wed"
    assert refused(data)[1] == "never_burns"


def test_a_myrtle_needs_a_tie_to_each_end_and_only_myrtle_has_ends() -> None:
    data = first_data()
    data["ties"] = [tie("door", "wed"), tie("wed", "son")]
    assert refused(data) == ("herbs[2].catches_from", "not_tied")
    data = first_data()
    del data["herbs"][2]["catches_from"]
    assert refused(data) == ("herbs[2].catches_from", "missing_field")
    data["herbs"][2]["catches_from"] = None
    assert case_from_data(data).herbs[2].catches_from is None
    data = first_data()
    data["herbs"][1]["passes_to"] = "son"
    assert refused(data) == ("herbs[1].passes_to", "unknown_field")


def test_ties_bind_two_known_herbs_once() -> None:
    data = first_data()
    data["ties"].append({"id": "loop", "herbs": ["door", "door"]})
    assert refused(data) == ("ties[2].herbs", "self_tie")
    data = first_data()
    data["ties"].append({"id": "again", "herbs": ["son", "door"]})
    assert refused(data) == ("ties", "duplicate_id")
    data = first_data()
    data["ties"][0]["herbs"] = ["door", "jory"]
    assert refused(data) == ("ties[0].herbs[1]", "unknown_id")


def test_burn_spare_and_wish_do_not_overlap() -> None:
    data = first_data()
    data["spare"] = ["door"]
    assert refused(data) == ("spare", "bad_value")
    data = bundle_data()
    data["wish"] = "son"
    assert refused(data) == ("wish", "bad_value")


def test_outcomes_follow_the_wish() -> None:
    data = first_data()
    data["outcomes"] = {"wish_kept": "a", "wish_lost": "b"}
    assert refused(data) == ("outcomes.done", "missing_field")
    data = bundle_data()
    data["outcomes"] = {"done": "a"}
    assert refused(data)[1] == "missing_field"


def test_herbs_from_is_the_shop_or_the_asker_and_the_askers_bundle_binds_nothing() -> None:
    data = first_data()
    data["herbs"][2]["ingredient"] = "leaf"
    assert case_from_data(data).herbs_from == "shop" and case_from_data(data).binds == ("leaf",)
    data["herbs_from"] = "asker"
    assert case_from_data(data).herbs_from == "asker" and case_from_data(data).binds == ()
    data["herbs_from"] = "garden"
    assert refused(data) == ("herbs_from", "bad_value")


def test_a_bundle_needs_two_herbs_and_a_tie() -> None:
    data = first_data()
    data["herbs"] = [herb("door", "reed", 0)]
    assert refused(data) == ("herbs", "too_few")
    data = first_data()
    data["ties"] = []
    assert refused(data) == ("ties", "too_few")


def test_the_guide_allows_only_its_current_step() -> None:
    guide = first().guide
    assert guide is not None
    step = current_step(guide, Plan(None, None, None))
    assert step is not None and step.act == Light("door")
    assert allowed(guide, Plan(None, None, None), Light("door"))
    assert not allowed(guide, Plan(None, None, None), Cut("door_son"))
    after = current_step(guide, Plan("door", None, None))
    assert after is not None and after.act == Cut("door_son")
    last = current_step(guide, Plan("door", None, "door_son"))
    assert last is not None and last.act == Commit()


def guide_failure(data: dict[str, Any]) -> str:
    return check_case(case_from_data(data)).failures[-1]


def test_a_commit_before_the_last_step_fails() -> None:
    data = first_data()
    data["guide"]["steps"].insert(0, {"act": {"kind": "commit"}, "lights": [], "do": "d", "why": "w"})
    assert guide_failure(data) == "guide_commit_not_last"


def test_a_guide_whose_plan_does_not_forget_fails() -> None:
    data = first_data()
    data["guide"]["steps"].pop(1)
    assert guide_failure(data) == "guide_unforgotten"


def test_a_guide_step_the_rules_refuse_fails() -> None:
    data = first_data()
    data["guide"]["steps"][0]["act"] = {"kind": "wet", "herb": "wed"}
    assert check_case(case_from_data(data)).failures == ("guide_refused",)
