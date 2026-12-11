"""A news line and an odd vignette are said at most once a save (docs/decisions/counter.md, "A visit's news is an ordered list
of candidates"; docs/decisions/days.md, "A slot with nothing more in it closes on a vignette, and the odd one is off")."""
from collections import Counter
from dataclasses import replace

import pytest

from gotobeds_app.engine import Slot, State, World, closing, new_game
from gotobeds_app.engine.counter.customers import FRONT, coming
from gotobeds_app.engine.counter.idle import close
from gotobeds_app.engine.counter.news import news_line, with_news_said
from tests.sim_contract.lib import library

W = library().world()
SEED = 1


def _arrivals(world: World, seed: int) -> list[str | None]:
    """The news each ordinary customer of the played days says as they reach the counter, in order, the save's `said` carried."""
    said: tuple[tuple[str, str, int], ...] = ()
    out: list[str | None] = []
    for d in world.content.days.played:
        for slot in FRONT:
            for visit in coming(world, seed, d.day, slot):
                state = with_news_said(replace(new_game(seed, world), day=d.day, next_up=(visit,), said=said), world)
                said = state.said
                out.append(news_line(state, world, world.content.visit_by_id[visit]))
    return out


def _off_closings(world: World, seed: int) -> list[str]:
    """The odd vignettes a year of closings says, nothing else in the slots."""
    state, out = State(seed=seed, day=1, slot=Slot.AFTERNOON, hours_left=4, turn=0), []
    for day in range(2, 330):
        for slot in (Slot.MORNING, Slot.AFTERNOON):
            state = replace(state, day=day, slot=slot)
            said = closing(state, world)
            out += [said.id] if said is not None and said.off else []
            state = close(state, world)
    return out


@pytest.mark.xfail(strict=True, reason="#822: a news line and an odd vignette repeat in one save")
def test_no_news_line_is_said_twice_in_a_save():
    lines = [x for x in _arrivals(W, SEED) if x is not None]
    assert lines and [x for x, n in Counter(lines).items() if n > 1] == []


@pytest.mark.xfail(strict=True, reason="#822: a news line and an odd vignette repeat in one save")
def test_no_odd_vignette_is_said_twice_in_a_save():
    odd = _off_closings(W, SEED)
    assert odd and [x for x, n in Counter(odd).items() if n > 1] == []
