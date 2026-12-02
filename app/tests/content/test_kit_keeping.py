"""The shipped first threading case: Kit's keeping is the keeping's guided First. Exactly one ring holds, and it is
the ring the guide threads; its result is the outcome id a commission reads; what it costs is the engine's, not the case's."""
import json

from gotobeds_app.services import shipped
from gotobeds_app.content.load import DATA
from gotobeds_app.minigames.ring import Case, Place, Plan, check_case, commit, rings, winners

def kit() -> Case:
    return shipped().threadings["kit_keeping"]


def test_kit_keeping_is_tiny_guided_and_passes_the_solver() -> None:
    keeping = kit()
    assert (keeping.places, len(keeping.charms)) == (4, 4) and keeping.guide is not None
    assert check_case(keeping).ok


def test_the_one_winning_ring_is_the_guided_ring() -> None:
    keeping = kit()
    assert keeping.guide is not None
    places = [s.act for s in keeping.guide.steps if isinstance(s.act, Place)]
    guided = tuple(p.charm for p in sorted(places, key=lambda p: p.at))
    [won] = winners(keeping)
    assert len(rings(keeping)) == 3 and won.verdict == "fast"
    assert sorted(won.charms) == sorted(guided)
    outcome = commit(keeping, Plan(guided))
    assert (outcome.kind, outcome.outcome) == ("held", "kit_kept")


def test_the_case_carries_no_cost_of_its_own() -> None:
    [entry] = [e for e in json.loads((DATA / "threadings.json").read_text(encoding="utf-8")) if e["id"] == "kit_keeping"]
    assert "cost" not in entry
