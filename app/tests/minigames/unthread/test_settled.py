"""A releasing on a keeping an earlier one let out: the format's `settled` subjects start freed and count as met, the
start check leaves them out, and `fewest_hours` is the hours a case from that cord needs."""
from dataclasses import replace

import pytest

from gotobeds_app.minigames.ring.unthread import (CaseFormatError, Plan, case_from_data, check_case, commit, fewest_hours,
                                                  reading, start, winners)
from tests.minigames.unthread.sample import first, let_out, maud, practice


def _second() -> dict[str, object]:
    return {"id": "second", "charms": [{"id": "thread", "name": "T", "kind": "name", "names": "supper", "rule": "r"},
                                       {"id": "grass", "name": "G", "kind": "root", "rule": "r"},
                                       {"id": "feather", "name": "F", "kind": "free", "rule": "r"}],
            "subjects": [{"id": "supper", "name": "the supper"}, {"id": "day", "name": "the day"}],
            "frees": ["supper", "day"], "settled": ["supper"], "hours": 1, "outcome": "o"}


def test_settled_parses_and_starts_freed() -> None:
    case = case_from_data(_second())
    assert case.settled == ("supper",)
    assert reading(case, start(case)).fates["supper"] == "freed"
    assert case_from_data({k: v for k, v in _second().items() if k != "settled"}).settled == ()


@pytest.mark.parametrize(("settled", "where", "reason"), [
    (["nobody"], "settled[0]", "settled_not_freed"),
    (["supper", "supper"], "settled", "duplicate_id"),
    (["supper", "day"], "settled", "nothing_to_free"),
])
def test_bad_settled_is_refused_where_it_is(settled: list[str], where: str, reason: str) -> None:
    with pytest.raises(CaseFormatError) as e:
        case_from_data({**_second(), "settled": settled})
    assert (e.value.where, e.value.reason) == (where, reason)


def test_a_settled_subject_is_met_and_left_out_of_the_start_check() -> None:
    case = let_out()
    assert reading(case, start(case)).fates == {"wed": "freed"}
    assert "start_unheld" not in check_case(case).failures
    unsettled = replace(case, settled=())
    assert reading(unsettled, start(unsettled)).fates == {}
    assert "start_unheld" in check_case(replace(maud(), charms=maud().charms[:4])).failures


def test_a_releasing_from_a_let_out_keeping_releases_with_the_settled_subject_met() -> None:
    case = replace(let_out(), hours=len(let_out().charms))
    [won, *_] = winners(case)
    done = commit(case, Plan(won))
    assert (done.kind, done.partial) == ("released", True)
    assert reading(case, Plan(won)).fates["wed"] == "freed"


def test_fewest_hours_is_the_shortest_winning_plan_whatever_the_case_says() -> None:
    assert [fewest_hours(c) for c in (first(), practice(), maud())] == [1, 2, 3]
    assert fewest_hours(replace(maud(), hours=1)) == 3
    hopeless = replace(first(), charms=tuple(c for c in first().charms if c.id != "feather"), guide=None)
    assert fewest_hours(hopeless) is None
