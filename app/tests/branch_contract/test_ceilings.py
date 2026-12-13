"""Serving both patrons of a mix for the most trust reaches the mix, and a miss leaves it reachable
(docs/decisions/trust.md, "Every way and ending has two routes"): each mix has a best-play route on file, the floor
plays it, and a mix whose two patrons served for the most trust fall outside the three-quarters rule is a failure of the
floor. The misses (each visit of the pair let go in turn) are the nightly floor's; here each test plays one route,
unchecked: the floor (the nightly's `floor` job) plays every route and every let-go run with every invariant checked."""
from dataclasses import replace

import pytest

from gotobeds_app.content import Library
from gotobeds_app.engine import trust
from gotobeds_app.services import shipped
from gotobeds_app.sim import play
from gotobeds_app.sim.branches.floor import best_play, check_best_play
from gotobeds_app.sim.branches.routes import load_routes, missing, route_player

MIXES = ("the_broker", "led_home", "boots_that_fit")
ENDING_DAY = 285
LED_HOME_WAYS_DONE = 122
"""The morning after Led home's best play finishes Lettice's way (day 121; Bryony's is day 89), with both patrons'
trust already final: an ending day the plant can move to, so its runs stop there rather than on the real one."""


def test_every_mix_has_a_best_play_route_and_nothing_else_does():
    w = shipped().world()
    routes = load_routes(w)
    endings = w.content.endings
    assert endings is not None
    found = {e.id: best_play(w, routes, e.id) for e in endings.endings}
    assert {t for t, r in found.items() if r is not None} == set(MIXES)
    assert all(set(next(e for e in endings.endings if e.id == t).patrons) <= set(r.best) for t, r in found.items() if r)


@pytest.mark.parametrize("mix", MIXES)
def test_serving_both_patrons_for_the_most_trust_reaches_the_mix(mix: str):
    assert check_best_play(shipped(), only=frozenset({mix}), checked=False) == []


@pytest.mark.parametrize("mix,top,second", [("the_broker", "abner", "wat"), ("led_home", "lettice", "bryony")])
def test_the_patrons_at_best_play_stand_inside_three_quarters(mix: str, top: str, second: str):
    lib = shipped()
    route = best_play(lib.world(), load_routes(lib.world()), mix)
    assert route is not None
    run = play(lib, 1, route.name, ENDING_DAY, using=route_player(route), checked=False)
    assert 4 * trust(run.state, second) >= 3 * trust(run.state, top) > 0


def _ending_moved_up(library: Library, weights: bool) -> Library:
    content = library.content
    assert content.endings is not None
    visits = content.visits if weights else tuple(
        replace(v, on_outcome={o: replace(r, trust=None) for o, r in v.on_outcome.items()}) for v in content.visits)
    return replace(library, content=replace(content, visits=visits, endings=replace(content.endings, day=LED_HOME_WAYS_DONE)))


@pytest.mark.parametrize("weights", [True, False])
def test_the_check_goes_red_when_the_trust_is_put_back(weights: bool):
    """Without the weights on Bryony's real-problem replies her best play is 4 against Lettice's 8. Played to an ending
    day moved up to when both ways are finished, the weights kept reach Led home, so the strip alone turns it red."""
    failures = check_best_play(_ending_moved_up(shipped(), weights), only=frozenset({"led_home"}), checked=False)
    assert [f.violation.detail.split(" is not reached")[0] for f in failures] == ([] if weights else ["led_home"])


def test_letting_a_visit_go_still_reaches_the_mix_when_a_later_visit_makes_it_up():
    lib = shipped()
    w = lib.world()
    route = best_play(w, load_routes(w), "led_home")
    assert route is not None
    kinds = {v.id: v.kind for v in w.content.visits}
    run = play(lib, 1, "miss", ENDING_DAY, using=route_player(missing(route, "bryony_gran_tired", kinds["bryony_gran_tired"])),
               checked=False)
    assert run.state.ending is not None and run.state.ending.id == "led_home"
