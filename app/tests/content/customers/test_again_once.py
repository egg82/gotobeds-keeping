"""A case family's return line is not said twice in a save while it has another to say (docs/decisions/counter.md,
"The front room's ordinary customers"): the third size of a family opens on words its second did not use."""
from collections import defaultdict
from dataclasses import replace

import pytest

from gotobeds_app.engine import World, new_game
from gotobeds_app.engine.counter.customers import family_key
from gotobeds_app.engine.counter.news import request_lines, with_news_said
from tests.sim_contract.lib import library

W = library().world()
SEED = 1
DAYS = (20, 100, 200)
"""A thaw, a green and a harvest day: one arrival of the family on each."""


def _families(world: World) -> list[tuple[str, ...]]:
    """Each case family with three sizes that return, its visits in data order."""
    out = defaultdict[str, list[str]](list)
    for v in world.content.visits:
        if v.kind == "diagnosis" and v.again:
            out[family_key(world.content, v.id)].append(v.id)
    return [tuple(vs) for vs in out.values() if len(vs) >= 3]


def _openings(world: World, visits: tuple[str, ...]) -> list[str]:
    """What each arrival of `visits`, one a day on DAYS, opens on, the save's `said` carried."""
    said: tuple[tuple[str, str, int], ...] = ()
    out: list[str] = []
    for visit, day in zip(visits, DAYS):
        state = with_news_said(replace(new_game(SEED, world), day=day, next_up=(visit,), said=said), world)
        said = state.said
        out.append(request_lines(state, world, world.content.visit_by_id[visit])[0])
    return out


def test_a_second_arrival_opens_on_a_return_line():
    families = _families(W)
    first, second, _ = _openings(W, families[0])
    assert families and first == W.content.visit_by_id[families[0][0]].request[0] and second != first


@pytest.mark.xfail(strict=True, reason="a family's third arrival says its return line again (#822 d)")
def test_a_third_arrival_opens_on_words_not_said_before():
    families = _families(W)
    repeats = [f[0] for f in families if (o := _openings(W, f))[2] in o[:2]]
    assert len(families) >= 32 and repeats == []
