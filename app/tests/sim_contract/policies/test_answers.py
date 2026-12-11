"""The answers readout (`sim/policies/answers.py`): it lists each offered answer of a visit that came and no run took, and each
clue no run saw, and it stops listing them once a run does."""
from dataclasses import replace

from gotobeds_app.engine import Choose, Serve, new_game
from gotobeds_app.sim.readout import Readout
from gotobeds_app.sim.run import Run
from gotobeds_app.sim.policies import Taken, unfound, unpicked
from gotobeds_app.sim.policies.answers import offered, taken
from tests.sim_contract.lib import library

LIBRARY = library()
WORLD = LIBRARY.world()
FOG = "josiah_fog_cough"


def _first_ask() -> tuple[str, str]:
    visit = next(v for v in WORLD.content.visits if v.kind == "ask" and len(v.picks) > 1)
    return visit.id, visit.picks[1].outcome


def test_a_diagnosis_offers_each_remedy_s_outcome_and_an_ask_each_pick():
    assert offered(LIBRARY, WORLD, FOG) == ("josiah_syrup", "josiah_honey", "josiah_tea")
    ask, _ = _first_ask()
    assert offered(LIBRARY, WORLD, ask) == tuple(p.outcome for p in WORLD.content.visit_by_id[ask].picks)


def test_an_answer_no_run_took_is_listed_and_a_visit_no_run_reached_is_not():
    came = Taken(came=frozenset({FOG}), picked=frozenset({(FOG, "josiah_syrup"), (FOG, "josiah_honey")}))
    assert unpicked(LIBRARY, WORLD, came) == [(FOG, "josiah_tea")]
    assert unpicked(LIBRARY, WORLD, Taken()) == []


def test_taking_the_answer_takes_it_off_the_list():
    ask, outcome = _first_ask()
    taken = Taken(came=frozenset({ask}))
    assert (ask, outcome) in unpicked(LIBRARY, WORLD, taken)
    assert (ask, outcome) not in unpicked(LIBRARY, WORLD, taken | Taken(picked=frozenset({(ask, outcome)})))


def test_a_clue_no_run_saw_is_listed_until_one_does():
    assert unfound(WORLD, Taken()) == ["ebba"]
    assert unfound(WORLD, Taken(clues=frozenset({"ebba"}))) == []


def _run(*log: Serve | Choose, clues: tuple[tuple[str, int], ...] = ()) -> Run:
    readout = Readout()
    readout.first_came[FOG] = 30
    return Run(1, "p", 31, replace(new_game(1, WORLD), clues=clues), log, (), readout, 0)


def test_a_run_s_serves_and_chosen_picks_are_the_answers_it_took_and_its_clues_the_ones_it_saw():
    ask, outcome = _first_ask()
    run = _run(Serve(FOG, "cold_coming", "bed_tea"), Choose(ask, outcome), clues=(("ebba", 40),))
    assert taken(LIBRARY, WORLD, run) == Taken(frozenset({FOG}), frozenset({(FOG, "josiah_tea"), (ask, outcome)}), frozenset({"ebba"}))
    assert taken(LIBRARY, WORLD, _run()).picked == frozenset()
