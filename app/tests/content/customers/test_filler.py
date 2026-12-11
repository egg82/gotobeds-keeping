"""A news candidate tagged `filler` is said only when its visit has no unsaid news of its own (docs/decisions/counter.md,
"A regular's news moves with the year")."""
from dataclasses import replace

from gotobeds_app.engine import News, State, World, new_game
from gotobeds_app.engine.counter.news import news_line
from tests.sim_contract.lib import library

W = library().world()
VISIT = W.content.visit_by_id["amos_hands_chilblains"]
OWN = VISIT.news[0].line
FILL = News("filler_line", None, "filler")


def _world(*news: News) -> World:
    villagers = tuple(replace(v, news=news) if v.id == VISIT.villager else v for v in W.content.villagers)
    return replace(W, content=replace(W.content, villagers=villagers))


def _said(state: State, *lines: str) -> State:
    return replace(state, said=tuple(("elsewhere", x, 1) for x in lines))


def test_a_filler_line_loses_to_the_visits_unsaid_news_and_wins_a_stay_whose_news_is_said() -> None:
    world, state = _world(FILL), new_game(1, W)
    assert news_line(state, world, VISIT) == OWN
    assert news_line(_said(state, *(n.line for n in VISIT.news)), world, VISIT) == "filler_line"


def test_a_filler_line_listed_first_still_comes_after_the_villagers_other_candidates() -> None:
    world, state = _world(FILL, News("plain", None, "ordinary")), new_game(1, W)
    assert news_line(state, world, VISIT) == "plain"
    assert news_line(_said(state, "plain", *(n.line for n in VISIT.news)), world, VISIT) == "filler_line"
