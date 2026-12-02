"""Serving both patrons of a mix for the most trust reaches the mix, and a miss leaves it reachable (docs/decisions.md,
"Serving both patrons at their best"): each mix has a best-play route on file, the floor plays it, and a mix whose two
patrons served for the most trust fall outside the three-quarters rule is a failure of the floor. The misses (each visit
of the pair let go in turn) are the nightly floor's; here each test plays one route."""
import re
import shutil
from pathlib import Path

import pytest

from gotobeds_app.content import load_content
from gotobeds_app.engine import trust
from gotobeds_app.services import shipped
from gotobeds_app.sim import play
from gotobeds_app.sim.branches.floor import best_play, check_best_play
from gotobeds_app.sim.branches.routes import load_routes, missing, route_player

DATA = Path(__file__).parents[2] / "gotobeds_app" / "content" / "data"
MIXES = ("the_broker", "led_home", "boots_that_fit")
ENDING_DAY = 285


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
    assert check_best_play(shipped(), only=frozenset({mix})) == []


@pytest.mark.parametrize("mix,top,second", [("the_broker", "abner", "wat"), ("led_home", "lettice", "bryony")])
def test_the_patrons_at_best_play_stand_inside_three_quarters(mix: str, top: str, second: str):
    lib = shipped()
    route = best_play(lib.world(), load_routes(lib.world()), mix)
    assert route is not None
    run = play(lib, 1, route.name, ENDING_DAY, using=route_player(route))
    assert 4 * trust(run.state, second) >= 3 * trust(run.state, top) > 0


@pytest.mark.parametrize("mix", ["the_broker", "led_home"])
def test_the_check_goes_red_when_the_trust_is_put_back(mix: str, tmp_path: Path):
    """Without the weights on Wat's and Bryony's real-problem replies their best play is 7 and 4 against 10 and 8."""
    data = tmp_path / "data"
    shutil.copytree(DATA, data)
    visits = data / "visits.json"
    visits.write_text(re.sub(r'"trust": \d+, ', "", visits.read_text()))
    failures = check_best_play(load_content(data), only=frozenset({mix}))
    assert [f.violation.detail.split(" is not reached")[0] for f in failures] == [mix]


def test_letting_a_visit_go_still_reaches_the_mix_when_a_later_visit_makes_it_up():
    lib = shipped()
    w = lib.world()
    route = best_play(w, load_routes(w), "led_home")
    assert route is not None
    kinds = {v.id: v.kind for v in w.content.visits}
    run = play(lib, 1, "miss", ENDING_DAY, using=route_player(missing(route, "bryony_gran_tired", kinds["bryony_gran_tired"])))
    assert run.failures == () and run.state.ending is not None and run.state.ending.id == "led_home"
