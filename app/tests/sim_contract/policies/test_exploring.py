"""The exploring player (`sim/players/exploring.py`): across consecutive seeds every remedy of a diagnosis is the one served,
and a clue is seen from its seed's day; played, a seed that turns to the sleep tea serves Josiah's fog cough with it."""
import random
from dataclasses import replace
from functools import cache
from itertools import chain

from gotobeds_app.engine import Command, Daylight, FindClue, Refused, Serve, State, apply, new_game
from gotobeds_app.sim.run import every_command
from gotobeds_app.minigames import bottle, forget
from gotobeds_app.sim import Run, play
from gotobeds_app.sim.players.exploring import CLUE_SPREAD, FIRST_CLUE_DAY, answer, clue
from gotobeds_app.sim.players.picks import take
from gotobeds_app.sim.policies import load_policies
from gotobeds_app.sim.policies.runs import policy_player
from tests.sim_contract.lib import library

LIBRARY = library()
WORLD = LIBRARY.world()
FOG = "josiah_fog_cough"
EXPLORER = next(p for p in load_policies() if p.name == "tries_every_answer")


@cache
def explored(seed: int) -> Run:
    """The explorer's first 40 days from `seed`, played once for the tests that read it."""
    return play(LIBRARY, seed, "tries_every_answer", 40, using=policy_player(WORLD, EXPLORER, None, seed), checked=False)


def test_consecutive_seeds_serve_each_remedy_of_a_diagnosis():
    case = LIBRARY.cases[FOG]
    served = {answer(LIBRARY, WORLD, seed, Serve(FOG, "x", "y")).remedy for seed in range(1, len(case.remedies) + 1)}
    assert served == {r.id for r in case.remedies}
    tea = next(s for s in range(1, 4) if answer(LIBRARY, WORLD, s, Serve(FOG, "x", "y")).remedy == "bed_tea")
    assert answer(LIBRARY, WORLD, tea, Serve(FOG, "x", "y")).condition == "cold_coming"


def test_the_clue_is_seen_from_the_seed_s_day_and_only_once():
    state = new_game(1, WORLD)
    day = FIRST_CLUE_DAY + 3 % CLUE_SPREAD
    assert clue(replace(state, day=day - 1), WORLD, 3) is None
    assert clue(replace(state, day=day), WORLD, 3) == FindClue("ebba")
    assert clue(replace(state, day=day, clues=(("ebba", day),)), WORLD, 3) is None


def test_a_played_seed_serves_the_tea_and_sees_the_clue():
    run = explored(2)
    assert Serve(FOG, "cold_coming", "bed_tea") in run.log
    assert [s for s, _ in run.state.clues] == ["ebba"]


def test_the_seeds_that_let_the_gating_offers_go_leave_them_unanswered():
    kept, let_go = explored(1), explored(2)
    assert dict(kept.state.results)["bryony_keep_gran"] == "gran_kept"
    assert dict(let_go.state.results)["bryony_keep_gran"] == "left"
    assert dict(let_go.state.results)["wat_kit_renewal"] == "none"
    assert not any(isinstance(c, Serve) and c.visit == "wat_kit_renewal" for c in let_go.log)


def after_wat_s_tonic(seed: int) -> State:
    """The explorer of `seed`, from day 60 with Wat's growing visit settled by the tonic (as the played seeds 3 and 6 have it
    by day 91), played until Wat's second chance has its result. Built, not walked: the walk to day 91 is most of the time."""
    state = replace(new_game(seed, WORLD), day=60)
    state = replace(state, results=(*state.results, ("wat_kit_grow", "wat_tonic")))
    player, rng = policy_player(WORLD, EXPLORER, None, seed), random.Random(seed)
    for _ in range(200):
        if "wat_kit_again" in dict(state.results):
            break
        state = apply(state, next(c for c in chain([player(state, LIBRARY, WORLD, rng)], every_command(state, LIBRARY, WORLD))
                                  if accepted(state, c)), WORLD)
    return state


def accepted(state: State, command: Command) -> bool:
    try:
        apply(state, command, WORLD)
    except Refused:
        return False
    return True


def test_the_seeds_that_let_wat_s_second_chance_go_keep_the_cough_visit_open():
    kept, let_go = after_wat_s_tonic(3), after_wat_s_tonic(6)
    assert dict(kept.results)["wat_kit_again"] == "kit_grows"
    assert dict(let_go.results)["wat_kit_again"] == "left"


def test_an_exploring_policy_takes_the_outcome_its_chooses_name_whatever_its_seed_turns_to():
    loose = next(p for p in load_policies() if p.name == "ties_the_knots_loose")
    run = play(LIBRARY, 1, loose.name, 160, using=policy_player(WORLD, loose, None, 1), checked=False)
    assert dict(run.state.results)["wilf_warts"] == "wilf_warts_loose"
    assert dict(run.state.results)["hob_knot"] == "hob_sprain_loose"
    assert not EXPLORER.chooses


def test_the_side_policy_takes_each_worse_winner_its_chooses_name():
    side = next(p for p in load_policies() if p.name == "takes_the_side_winners")
    for visit, outcome in side.chooses:
        reply = WORLD.content.visit_by_id[visit].on_outcome[outcome].daylight
        command = take(LIBRARY, WORLD.content.visit_by_id[visit], outcome)
        assert reply is not None and isinstance(command, Daylight)
        if reply.kind == "bottle":
            sealed = bottle.seal(LIBRARY.callings[reply.case].case, bottle.Plan(command.plan))
        else:
            light, wet, cut = (x or None for x in command.plan)
            sealed = forget.commit(LIBRARY.forgettings[reply.case], forget.Plan(light, wet, cut))
        assert sealed.outcome == outcome, visit
