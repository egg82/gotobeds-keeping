"""The careful player meets each patron's fate (`sim/policies/aims.py`, `fate_outcomes`): where an unharmful outcome of a
visit writes a list entry that meets a fate, it serves that one, read through `fixed.fate_routes`, never by id or text."""
from dataclasses import replace

from gotobeds_app.services import shipped
from gotobeds_app.sim.policies import load_policies
from gotobeds_app.sim.policies.aims import HARMFUL_REPLIES, fate_outcomes, policy_aims

WORLD = shipped().world()
CAREFUL = replace(next(p for p in load_policies() if p.name == "careful"), miss=0.0, diagnosis_error=0.0)


def test_each_visit_that_writes_a_fate_names_the_result_it_writes():
    writes = fate_outcomes(WORLD)
    assert writes and all(states and beat in WORLD.content.visit_by_id for beat, states in writes.items())
    assert writes["abner_maud_changing"] == {"maud_changing"}


def test_the_careful_player_serves_the_outcome_that_writes_a_fate_where_an_unharmful_one_does():
    aims = dict(policy_aims(WORLD, CAREFUL, "everyone_else", 1))
    unharmful_writer = 0
    for beat, results in fate_outcomes(WORLD).items():
        visit = WORLD.content.visit_by_id[beat]
        writers = [o for o, r in visit.on_outcome.items() if r.meets == "real_problem" and all(
            getattr(r, f) is None for f in HARMFUL_REPLIES) and (
            o if r.releases is None else WORLD.releases[r.releases].outcome) in results]
        if writers and beat in aims:
            unharmful_writer += 1
            assert aims[beat] in writers, beat
    assert unharmful_writer


def test_abner_s_changing_visit_is_served_the_release_that_writes_his_name_not_the_one_that_writes_none():
    assert dict(policy_aims(WORLD, CAREFUL, "everyone_else", 1))["abner_maud_changing"] == "abner_release_whole"
