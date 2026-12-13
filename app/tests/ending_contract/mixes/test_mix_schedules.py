"""The broker and Led home need both ways finished (docs/decisions/endings.md, "The patron who trusts you most picks the
ending"), so a player must be able to finish both in one run and still keep both patrons' trust inside the mix's rule.
For each, two distinct routes on file (`sim/branches/routes.json`), played by the steered simulator player from a new
game, finish both ways and reach the mix. A content change that leaves either mix with fewer than two
such routes fails here; the answer is content, never a looser rule (owner ruling on #104 and #111). The rule covers every
ending, so Boots that fit, which needs Bryony's way left unfinished, has two as well. A pull request plays the first route of each mix and the nightly the rest. Each route is played unchecked
here: the route floor (`sim/branches/floor.py`, the nightly's `floor` job) plays every route on file with every invariant
checked, and with each visit let go in turn."""
import pytest

from gotobeds_app.engine import finishing_piece, trust
from gotobeds_app.services import shipped
from gotobeds_app.sim import play
from gotobeds_app.sim.branches.routes import Route, load_routes, route_player
from tests.nightly import per_class

ENDING_DAY = 284
MIXES = ("the_broker", "led_home", "boots_that_fit")


def _routes() -> dict[str, Route]:
    return {r.name: r for r in load_routes(shipped().world()) if r.to in MIXES}


def _mix_of(name: str) -> str:
    return _routes()[name].to


@pytest.mark.parametrize("name", per_class(list(_routes()), _mix_of))
def test_a_schedule_finishes_both_ways_and_reaches_the_mix(name: str):
    route = _routes()[name]
    lib = shipped()
    w = lib.world()
    run = play(lib, 1, name, ENDING_DAY, using=route_player(route), checked=False)
    endings = w.content.endings
    assert endings is not None
    row = next(e for e in endings.endings if e.id == route.to)
    learned = {x for x, _ in run.state.learned}
    for patron in row.patrons:
        piece = finishing_piece(w, patron)
        assert piece is not None and (piece.id in learned) == (patron in row.finished), patron
    top = max(row.finished, key=lambda p: trust(run.state, p))
    second = next(p for p in row.patrons if p != top)
    assert trust(run.state, second) > 0 and 4 * trust(run.state, second) >= 3 * trust(run.state, top)
    assert run.state.ending is not None and run.state.ending.id == route.to


def test_each_mix_has_two_distinct_schedules():
    by_mix: dict[str, set[frozenset[tuple[str, str]]]] = {}
    for route in _routes().values():
        by_mix.setdefault(route.to, set()).add(frozenset(route.aims))
    assert {m: len(s) >= 2 for m, s in by_mix.items()} == {m: True for m in MIXES}
