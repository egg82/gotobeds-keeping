"""Each visit's noise is its own (`sim/policies/aims.py`, `_rolls`): a visit added to the content, wherever it stands in the
content's order, leaves what every other visit is aimed at as it was."""
from dataclasses import replace

import pytest

from gotobeds_app.engine import Visit, World
from gotobeds_app.services import shipped
from gotobeds_app.sim.policies import Policy, load_policies
from gotobeds_app.sim.policies.aims import policy_aims

WORLD = shipped().world()
POLICIES = {p.name: p for p in load_policies()}
ADDED = "added_for_the_test"
SEEDS = range(1, 6)


def _with(visit: Visit, at: int) -> World:
    """The shipped world with a copy of `visit` under a new id, `at` that place in the content's order and at the counter
    beside the visit it copies."""
    content = WORLD.content
    visits = (*content.visits[:at], replace(visit, id=ADDED), *content.visits[at:])
    played = tuple(replace(d, beats={s: tuple(b for beat in beats for b in ((beat, ADDED) if beat == visit.id else (beat,)))
                                     for s, beats in d.beats.items()}) for d in content.days.played)
    return replace(WORLD, content=replace(content, visits=visits, days=replace(content.days, played=played)))


def _first(policy: Policy, aim: str | None) -> Visit:
    """The first diagnosis the policy aims at, or misreads, so that a copy of it draws from every kind of roll the policy has."""
    sure = replace(policy, miss=0.0, misreads=1.0 if policy.misreads else 0.0)
    aimed = dict(policy_aims(WORLD, sure, aim, 1))
    return next(v for v in WORLD.content.visits if v.kind == "diagnosis" and aimed.get(v.id, "none") != "none")


@pytest.mark.parametrize("name,aim,change", [
    ("drifts", None, {}),
    ("aims_one", "honest_prices", {}),
    ("careful", "everyone_else", {}),
    ("misreads_the_symptom", None, {"serves": None}),
])
def test_a_visit_added_to_the_content_changes_no_other_visit_s_roll(name: str, aim: str | None, change: dict[str, None]):
    policy = replace(POLICIES[name], **change)
    copied = _first(policy, aim) if name != "drifts" else next(v for v in WORLD.content.visits if v.kind == "diagnosis")
    drew = False
    for world in (_with(copied, 0), _with(copied, len(WORLD.content.visits) // 2)):
        for seed in SEEDS:
            before, after = dict(policy_aims(WORLD, policy, aim, seed)), dict(policy_aims(world, policy, aim, seed))
            drew = drew or ADDED in after
            assert {v: o for v, o in after.items() if v != ADDED} == before
    assert drew, "control: the added visit was aimed at in some run"
