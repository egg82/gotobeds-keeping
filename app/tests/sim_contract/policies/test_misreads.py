"""The misreading coverage policy (`sim/policies/aims.py`, `_misread`): at a diagnosis whose replies meet a real problem, with
its `misreads` chance it serves an outcome that does not, read from the visit's replies and never by visit id; a visit
whose replies meet no real problem is never misread, and the careful player never misreads an unaimed visit."""
from dataclasses import replace

from gotobeds_app.services import shipped
from gotobeds_app.sim.policies import load_policies
from gotobeds_app.sim.policies.aims import policy_aims

WORLD = shipped().world()
POLICIES = {p.name: p for p in load_policies()}
MISREADS = POLICIES["misreads_the_symptom"]
SURE = replace(MISREADS, serves=None, miss=0.0, neglect=0.0, misreads=1.0)
GRIEF = ("hob_sleep_grief_harvest", "ivy_sleep_grief_green", "ivy_sleep_grief_harvest")
def _real(visit_id: str) -> set[str]:
    return {o for o, r in WORLD.content.visit_by_id[visit_id].on_outcome.items() if r.meets == "real_problem"}


def test_a_sure_misread_serves_a_wrong_remedy_at_each_visit_with_a_real_problem_and_at_no_other():
    aims = dict(policy_aims(WORLD, SURE, None, 1))
    split = {v.id for v in WORLD.content.visits if v.kind == "diagnosis" and _real(v.id) and set(v.on_outcome) - _real(v.id)}
    assert set(aims) == split and set(GRIEF) <= split
    assert all(o in WORLD.content.visit_by_id[v].on_outcome and o not in _real(v) for v, o in aims.items())
