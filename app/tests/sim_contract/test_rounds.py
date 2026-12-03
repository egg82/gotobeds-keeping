"""Within a season every villager with visits left comes once before any comes twice (`sim/rounds.py`): the check goes red
on a planted draw that jumps the round and stays quiet on a full round, the spread reads out how far apart the villagers
with visits left stand, and the shipped draw's runs hold it (#475)."""
from collections import defaultdict

from gotobeds_app.sim import play
from gotobeds_app.sim.rounds import Rounds
from tests.sim_contract.lib import library

SEASON = "winter"
EARLY = 20


def _visits() -> dict[str, list[str]]:
    world = library().world()
    pool = world.content.customers
    assert pool is not None
    out = defaultdict[str, list[str]](list)
    for c in pool.of(SEASON):
        out[world.content.visit_by_id[c.visit].villager].append(c.visit)
    assert len(out) >= 3 and any(len(v) >= 2 for v in out.values())
    return out


def _rounds(order: list[str]) -> Rounds:
    world, rounds = library().world(), Rounds()
    for visit in order:
        rounds.draw(world, SEASON, 3, visit)
    return rounds


def test_a_villager_drawn_twice_while_another_with_visits_left_has_not_come_is_a_jump() -> None:
    by = _visits()
    twice = next(v for v, xs in by.items() if len(xs) >= 2)
    planted = _rounds([by[twice][0], by[twice][1]])
    assert planted.jumped == 1 and planted.spread[SEASON] == 2, "the control: a planted draw goes red"
    round_one = [xs[0] for xs in by.values()]
    fair = _rounds([*round_one, by[twice][1]])
    assert fair.jumped == 0 and fair.spread[SEASON] <= 1


def test_the_shipped_draw_never_jumps_a_round_and_stays_within_one() -> None:
    run = play(library(), 1, "obliging", EARLY)
    assert run.readout.rounds.jumped == 0 and set(run.readout.rounds.spread) >= {"winter"}
    assert all(s <= 1 for s in run.readout.rounds.spread.values())
