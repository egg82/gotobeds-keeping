"""All problems come back, in the documented check order, from a pure function."""
import copy

from gotobeds_app.content import Problem, check_content
from gotobeds_app.content.cases import cases_from_data
from tests.calendar_contract.build import cal
from tests.content_contract.build import Data, calendar, content, data, line, listing, put


def broken() -> Data:
    """One problem from each of the five checks."""
    d = data()
    put(d, ("lines", 5, "speaker"), "nobody")                                    # 1 references: unknown speaker
    d["lines"].append(line("orphan", "ann", "x"))                                # 2 speech: unused line
    del d["visits"][0]["on_outcome"]["o_tea"]                                    # 3 visits: missing outcome
    d["cases"].append({**copy.deepcopy(d["cases"][0]), "id": "case_b", "truth": {"f_cough": "no", "f_pale": "yes"}})  # 4
    d["days"]["unplaced"] = []                                                   # 5 placement: scene unplaced
    return d


def test_every_problem_is_returned_not_only_the_first() -> None:
    reasons = [r for _, r, _ in listing(broken())]
    assert "unknown_id" in reasons and "wrong_speaker" in reasons and "unused_line" in reasons
    assert "missing_outcome" in reasons and "case_fails" in reasons and "unplaced" in reasons


def test_problems_follow_the_order_references_speech_visits_cases_placement() -> None:
    reasons = [r for _, r, _ in listing(broken())]
    stages = [reasons.index(r) for r in ("unknown_id", "wrong_speaker", "unused_line", "missing_outcome", "case_fails",
                                         "unplaced")]
    assert stages == sorted(stages)
    assert len(set(stages)) == 6


def test_wrong_speaker_problems_come_before_every_unused_line_problem() -> None:
    d = data()
    d["lines"].append(line("orphan", "ann", "x"))
    put(d, ("lines", 5, "speaker"), "ann")
    d["lines"].append(line("orphan2", "bo", "x"))
    reasons = [r for _, r, _ in listing(d)]
    assert reasons == ["wrong_speaker", "unused_line", "unused_line"]


def test_the_result_is_a_tuple_of_problems_and_empty_when_sound() -> None:
    d = data()
    c = content(d)
    got = check_content(c, calendar(), cases_from_data(d["cases"]))
    assert got == () and isinstance(got, tuple)
    bad = check_content(content(broken()), calendar(), cases_from_data(broken()["cases"]))
    assert isinstance(bad, tuple) and all(isinstance(p, Problem) for p in bad)


def test_a_problem_carries_where_reason_and_detail() -> None:
    d = data()
    del d["visits"][0]["on_outcome"]["o_tea"]
    [p] = [p for p in check_content(content(d), calendar(), cases_from_data(d["cases"])) if p.reason == "missing_outcome"]
    assert (p.where, p.reason, tuple(p.detail)) == ("visits[0].on_outcome", "missing_outcome", ("o_tea",))


def test_every_problem_but_the_documented_ones_has_an_empty_detail() -> None:
    for where, reason, detail in listing(broken()):
        assert (detail == ()) == (reason not in ("missing_outcome", "case_fails")), (where, reason)


def test_checking_is_repeatable_and_leaves_its_inputs_alone() -> None:
    d = broken()
    c, cases = content(d), cases_from_data(d["cases"])
    before = (repr(c), list(cases))
    first = check_content(c, calendar(), cases)
    second = check_content(c, calendar(), cases)
    assert first == second and (repr(c), list(cases)) == before


def test_the_calendar_given_is_the_calendar_checked_against() -> None:
    d = data()
    c, cases = content(d), cases_from_data(d["cases"])
    assert check_content(c, calendar(), cases) == ()
    got = check_content(c, cal("2000-01-01"), cases)  # a calendar with no events
    assert [(p.where, p.reason) for p in got] == [("ingredients[1].from[1]", "unknown_id")]
