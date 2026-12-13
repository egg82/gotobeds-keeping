"""The unguided daylight knots record two accepted outcomes, rooted and loose, keyed on the goal's `rooted` reading
(docs/decisions/workings.md, "Every working has an everyday form at the counter"); the guided First has one tie only."""
import pytest

from gotobeds_app.minigames import ring
from gotobeds_app.services import shipped

UNGUIDED = ("wilf_warts", "hob_sprain", "agnes_wart")


def _split(case: ring.Case) -> tuple[list[ring.Ring], list[ring.Ring]]:
    won = ring.winners(case)
    rooted = [r for r in won if ring.reading(case, ring.Plan(r.charms)).subjects[case.goal].rooted]
    return rooted, [r for r in won if r not in rooted]


@pytest.mark.parametrize("case_id", UNGUIDED)
def test_a_rooted_and_a_loose_winning_tie_record_different_outcomes(case_id: str) -> None:
    case = shipped().threadings[case_id]
    rooted, loose = _split(case)
    assert rooted and loose
    tied = {ring.commit(case, ring.Plan(r.charms)).outcome for r in rooted}
    left = {ring.commit(case, ring.Plan(r.charms)).outcome for r in loose}
    assert len(tied) == 1 and len(left) == 1 and tied != left


def test_the_guided_first_allows_one_action_per_step_so_ties_one_ring_and_one_outcome() -> None:
    case = shipped().threadings["wilf_sprain"]
    assert case.guide is not None and not case.rooted
    plan = ring.start(case)
    every = [ring.Place(c.id, at) for c in case.charms for at in range(case.places)] + [ring.Commit()]
    for step in case.guide.steps:
        assert [a for a in every if ring.allowed(case.guide, plan, a)] == [step.act]
        if isinstance(step.act, ring.Place):
            plan = ring.place(case, plan, step.act.charm, step.act.at)
    outcome = ring.commit(case, plan)
    assert outcome.kind == "held" and case.outcomes == (outcome.outcome,)
