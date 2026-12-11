"""A news line and an odd vignette are said at most once a save (docs/decisions/counter.md, "The front room's ordinary customers";
docs/decisions/days.md, "A slot with nothing more in it closes on a vignette, and the odd one is off")."""
from collections import Counter
from dataclasses import replace

import pytest

from gotobeds_app.engine import Slot, State, World, closing, new_game
from gotobeds_app.engine.counter.customers import FRONT, coming
from gotobeds_app.engine.counter.idle import close
from gotobeds_app.engine.counter.news import candidates, news_line, with_news_said
from gotobeds_app.sim.story.said.news import News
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
    state, out = State(seed=seed, day=1, slot=Slot.AFTERNOON, hours_left=4, turn=0), list[str]()
    for day in range(2, 330):
        for slot in (Slot.MORNING, Slot.AFTERNOON):
            state = replace(state, day=day, slot=slot)
            said = closing(state, world)
            out += [said.id] if said is not None and said.off else []
            state = close(state, world)
    return out


def test_no_news_line_is_said_twice_in_a_save():
    lines = [x for x in _arrivals(W, SEED) if x is not None]
    assert lines and [x for x, n in Counter(lines).items() if n > 1] == []


def test_no_odd_vignette_is_said_twice_in_a_save():
    odd = _off_closings(W, SEED)
    assert odd and [x for x, n in Counter(odd).items() if n > 1] == []


def test_a_visit_with_every_candidate_said_brings_no_news_and_the_readout_counts_the_silence():
    visit = next(W.content.visit_by_id[v] for d in W.content.days.played for s in FRONT for v in coming(W, SEED, d.day, s))
    day = next(d.day for d in W.content.days.played if visit.id in [v for s in FRONT for v in coming(W, SEED, d.day, s)])
    every = tuple(("elsewhere", n.line, 1) for n in candidates(W, visit))
    fresh = replace(new_game(SEED, W), day=day, next_up=(visit.id,))
    said, silent = News(), News()
    said.reach(fresh, W)
    silent.reach(replace(fresh, said=every), W)
    assert news_line(replace(fresh, said=every), W, visit) is None
    season = W.calendar.facts(day).season
    assert said.per_season() == {season: (1, 0, 0)}
    assert silent.per_season() == {season: (0, 1, 0)}


def _first_visit_with_news():
    for d in W.content.days.played:
        for slot in FRONT:
            for v in coming(W, SEED, d.day, slot):
                if W.content.visit_by_id[v].news:
                    return d.day, W.content.visit_by_id[v]
    raise AssertionError("no visit with news")


def test_a_reload_in_the_same_stay_keeps_the_line_it_said():
    day, visit = _first_visit_with_news()
    state = with_news_said(replace(new_game(SEED, W), day=day, next_up=(visit.id,)), W)
    line = news_line(state, W, visit)
    assert line is not None and news_line(state, W, visit) == line


@pytest.mark.xfail(strict=True, reason="a returning visit re-says its kept line")
def test_a_visit_in_a_later_stay_does_not_say_the_line_of_its_earlier_stay():
    day, visit = _first_visit_with_news()
    first = news_line(replace(new_game(SEED, W), day=day, next_up=(visit.id,)), W, visit)
    later = replace(new_game(SEED, W), day=day + 40, next_up=(visit.id,), said=((visit.id, first, day),))
    assert news_line(later, W, visit) != first
    assert with_news_said(later, W).said.count((visit.id, first, day)) == 1
