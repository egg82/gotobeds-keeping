"""The player's name has two routes: Josiah's fog syrup in the spring, and Maud's angelica draught in August when the
syrup was never handed over (docs/decisions/grimoire.md, "The name is earned by a recipe in the shopkeeper's own
hand")."""
import random

from gotobeds_app.content import Library
from gotobeds_app.engine import State, World, Command
from gotobeds_app.sim import play
from gotobeds_app.sim.players import working_player

from tests.sim_contract.lib import library

SPRING = "josiah_fog_cough"


def _missing_josiah(state: State, lib: Library, world: World, rng: random.Random) -> Command:
    return working_player(state, lib, world, rng, obliging=False, avoid=frozenset({SPRING}))


def test_every_recipe_in_the_players_hand_is_handed_over_by_some_visit_and_there_are_two_routes() -> None:
    content = library().content
    own = {r.makes for r in content.recipes if r.author == "you"}
    handed = {r.hands_over for v in content.visits for r in v.on_outcome.values() if r.hands_over is not None}
    assert len(own) >= 2 and own <= handed


def test_the_spring_case_earns_the_name_by_the_first_visit_that_follows_it() -> None:
    run = play(library(), 1, "diligent", 33, checked=False)
    assert run.failures == ()
    assert dict(run.state.results)[SPRING] == "josiah_syrup" and run.state.earned_name is True


def test_a_run_that_misses_the_spring_case_has_no_name_until_maud_has_her_angelica() -> None:
    before = play(library(), 1, "diligent", 184, using=_missing_josiah, checked=False)
    assert before.failures == () and before.state.earned_name is False and dict(before.state.results)[SPRING] == "none"


def test_the_second_route_earns_it_after_august() -> None:
    after = play(library(), 1, "diligent", 190, using=_missing_josiah, checked=False)
    assert after.failures == () and dict(after.state.results)["abner_maud_dropsy"] == "abner_angelica"
    assert after.state.earned_name is True
