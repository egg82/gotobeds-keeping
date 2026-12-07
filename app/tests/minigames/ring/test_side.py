"""A keeping that may win with a side effect (docs/decisions/workings.md, "A working may win with a side effect"): a ring
that holds its goal and the case's side subject ties off with the side's outcome; the solver counts only the clean
winners against `MAX_WIN_SHARE`, needs one, and needs the side effect to be reachable."""
import copy
from typing import Any

import pytest

from gotobeds_app.minigames.ring import CaseFormatError, Plan, case_from_data, check_case, commit, reading, with_side
from tests.minigames.ring.sample import charm

COTTAGE: dict[str, Any] = {
    "id": "cottage",
    "places": 4,
    "charms": [charm("key", "name", names="cottage"), charm("nail", "hold"), charm("grass", "root"), charm("feather", "free"),
               charm("string", "name", names="latch")],
    "subjects": [{"id": "cottage", "name": "the cottage"}, {"id": "latch", "name": "Gran's latch"}],
    "goal": "cottage",
    "holds": {"fast": "kept"},
    "side": {"subject": "latch", "holds": {"fast": "kept_latch"}},
}
SIDE_RING = ("grass", "key", "nail", "string")
CLEAN_RING = ("feather", "string", "key", "nail")


def cottage(**changes: Any) -> dict[str, Any]:
    data = copy.deepcopy(COTTAGE)
    data.update(changes)
    return data


def test_a_ring_holding_the_side_subject_too_ties_off_with_the_sides_outcome() -> None:
    case = case_from_data(cottage())
    side, clean = commit(case, Plan(SIDE_RING)), commit(case, Plan(CLEAN_RING))
    assert (side.kind, side.outcome, side.side) == ("held", "kept_latch", True)
    assert (clean.kind, clean.outcome, clean.side) == ("held", "kept", False)
    assert with_side(case, reading(case, Plan(SIDE_RING))) and not with_side(case, reading(case, Plan(CLEAN_RING)))
    assert case.outcomes == ("kept", "kept_latch")


def test_a_case_without_a_side_never_wins_with_one() -> None:
    data = cottage()
    del data["side"]
    case = case_from_data(data)
    assert commit(case, Plan(SIDE_RING)).outcome == "kept" and not with_side(case, reading(case, Plan(SIDE_RING)))


@pytest.mark.parametrize(("side", "where", "reason"), [
    ({"subject": "gran", "holds": {"fast": "x"}}, "side.subject", "unknown_id"),
    ({"subject": "cottage", "holds": {"fast": "x"}}, "side.subject", "bad_value"),
    ({"subject": "latch", "holds": {"asked": "x"}}, "side.holds", "bad_value"),
    ({"subject": "latch", "holds": {"fast": "kept"}}, "side.holds", "same_outcome"),
    ({"subject": "latch", "holds": {}}, "side.holds", "too_few"),
    ({"subject": "latch", "holds": {"fast": "x"}, "price": 2}, "side.price", "unknown_field"),
    ({"holds": {"fast": "x"}}, "side.subject", "missing_field"),
])
def test_a_bad_side_is_refused_where_it_is_wrong(side: dict[str, Any], where: str, reason: str) -> None:
    with pytest.raises(CaseFormatError) as e:
        case_from_data(cottage(side=side))
    assert (e.value.where, e.value.reason) == (where, reason)


def test_the_solver_splits_the_winners_and_counts_only_the_clean_ones_against_the_share() -> None:
    check = check_case(case_from_data(cottage()))
    assert check.ok
    assert (len(check.rings), len(check.winners), len(check.clean)) == (15, 4, 3)
    assert check.win_share == pytest.approx(3 / 15)
    wider = check_case(case_from_data(cottage(places=5, charms=[*COTTAGE["charms"], charm("withy", "hold")])))
    assert len(wider.winners) / len(wider.rings) > 0.4 >= wider.win_share and wider.ok, "a side winner is no shortcut"


def test_a_side_effect_that_no_ring_reaches_fails() -> None:
    no_namer = cottage(charms=COTTAGE["charms"][:4])
    assert "unreachable_side" in check_case(case_from_data(no_namer)).failures


def test_a_case_whose_every_winner_has_the_side_effect_fails_as_having_no_winner() -> None:
    forced = cottage(places=3, charms=[COTTAGE["charms"][0], COTTAGE["charms"][1], COTTAGE["charms"][4]])
    check = check_case(case_from_data(forced))
    assert check.winners and not check.clean and "no_winner" in check.failures
