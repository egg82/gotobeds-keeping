"""The releasing rules: the cord closes up behind each charm taken off, fates settle once and for good, and only a
released plan unthreads."""
import pytest

from gotobeds_app.minigames.ring.unthread import Act, Plan, Refused, commit, reading, start, take, undo
from tests.minigames.unthread.sample import first, maud, practice


def test_the_keeping_as_it_hangs_holds_its_subject_with_the_feather_silenced() -> None:
    r = reading(first(), start(first()))
    assert r.left == (0, 1, 2, 3, 4)
    assert r.quiet == (2, 4)  # the grass and the feather sit beside the lead
    assert r.acts == (Act(1, 0, "supper", "hold"),)
    assert r.fates == {} and r.status == "open"


def test_taking_a_charm_off_closes_the_cord_and_places_keep_their_numbers() -> None:
    r = reading(first(), Plan(("lead",)))
    assert r.left == (0, 1, 2, 4)
    assert r.quiet == ()
    assert Act(4, 0, "supper", "free") in r.acts  # the feather closes up onto the thread, round the cord
    assert Act(2, 1, "supper", "root") not in r.acts  # the grass sits beside the brass ring, which names nothing
    assert r.fates == {"supper": "freed"} and r.status == "released"


def test_quiet_places_keep_their_numbers_once_the_cord_closes() -> None:
    r = reading(practice(), Plan(("brass",)))
    assert r.left == (0, 2, 3, 4)
    assert r.quiet == (2, 4)  # the feather and the grass, still beside the lead


def test_taking_off_the_charm_that_names_the_day_loses_it_for_good() -> None:
    r = reading(first(), Plan(("thread",)))
    assert r.fates == {"supper": "lost"} and r.status == "spoiled"


def test_a_fate_once_settled_stays_whatever_comes_off_after() -> None:
    case = practice()
    lost = reading(case, Plan(("thread",)))
    assert lost.fates == {"day": "lost"}
    with pytest.raises(Refused) as refused:
        take(case, Plan(("thread",)), "lead")
    assert refused.value.reason == "settled"


def test_order_matters_in_the_cascade() -> None:
    case = maud()
    assert reading(case, Plan(("lead", "button", "abner"))).status == "released"
    assert reading(case, Plan(("button",))).fates.get("wed") == "lost"  # the lead closes onto Abner's ring
    assert reading(case, Plan(("lead", "abner"))).status != "released"


def test_a_kept_subject_freed_spoils_the_releasing() -> None:
    case = maud()
    spoiled = [p for p in (("lead", "grass"), ("lead", "nail")) if reading(case, Plan(p)).status == "spoiled"]
    assert spoiled, "some early take must free or lose a day that should stay"
    for p in spoiled:
        assert any(s != "wed" for s in reading(case, Plan(p)).fates)


@pytest.mark.parametrize(("plan", "charm", "code"), [
    ((), "nope", "unknown_charm"),
    (("lead",), "lead", "charm_gone"),
    (("lead",), "grass", "settled"),
])
def test_take_refusals(plan: tuple[str, ...], charm: str, code: str) -> None:
    with pytest.raises(Refused) as refused:
        take(first(), Plan(plan), charm)
    assert refused.value.reason == code


def test_no_more_charms_come_off_than_the_hours() -> None:
    case = practice()
    with pytest.raises(Refused) as refused:
        take(case, Plan(("lead", "feather")), "brass")
    assert refused.value.reason == "out_of_hours"


def test_undo_puts_the_last_charm_back() -> None:
    assert undo(first(), Plan(("lead",))) == start(first())
    with pytest.raises(Refused) as refused:
        undo(first(), start(first()))
    assert refused.value.reason == "nothing_taken"


def test_commit_releases_only_a_released_plan_and_says_whether_it_is_partial() -> None:
    whole = commit(first(), Plan(("lead",)))
    assert (whole.kind, whole.outcome, whole.partial) == ("released", "supper_freed", False)
    hem = commit(maud(), Plan(("lead", "button", "abner")))
    assert (hem.kind, hem.outcome, hem.partial) == ("released", "wed_freed", True)
    for plan in ((), ("thread",), ("brass",)):
        out = commit(first(), Plan(plan))
        assert (out.kind, out.outcome, out.partial) == ("unreleased", None, False)


def test_commit_refuses_a_plan_the_rules_would_not_build() -> None:
    with pytest.raises(Refused) as refused:
        commit(practice(), Plan(("thread", "lead")))
    assert refused.value.reason == "settled"
