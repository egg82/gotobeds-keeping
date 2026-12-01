"""The shipped first threading case: Kit's keeping is the keeping's guided First. Exactly one ring holds, and it is
the ring the guide threads; its result is the outcome id a commission reads; its cost is marked as a placeholder."""
import json

from gotobeds_app.content import load_content
from gotobeds_app.content.load import DATA
from gotobeds_app.minigames.ring import Case, Place, Plan, check_case, commit, rings, winners

def kit() -> Case:
    return load_content().threadings["kit_keeping"]


def test_kit_keeping_is_tiny_guided_and_passes_the_solver() -> None:
    keeping = kit()
    assert keeping.places == 3 and keeping.guide is not None
    assert check_case(keeping).ok


def test_the_one_winning_ring_is_the_guided_ring() -> None:
    keeping = kit()
    assert keeping.guide is not None
    guided = tuple(s.act.charm for s in keeping.guide.steps if isinstance(s.act, Place))
    [won] = winners(keeping)
    assert len(rings(keeping)) == 4 and won.verdict == "fast"
    assert sorted(won.charms) == sorted(guided)
    outcome = commit(keeping, Plan(guided))
    assert (outcome.kind, outcome.outcome, outcome.years) == ("held", "kit_kept", keeping.years)


def test_the_cost_is_marked_as_a_placeholder() -> None:
    [entry] = [e for e in json.loads((DATA / "threadings.json").read_text(encoding="utf-8")) if e["id"] == "kit_keeping"]
    assert entry["cost"]["source"] == "placeholder"
