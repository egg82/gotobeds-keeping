"""Figures once an ending is fixed (`marsh/figure.py`, `stands_at`, `shopkeeper_at`): from its figure's day Ebba stands
where the ending's fiction puts her, or nowhere on the causeway; before that day, or in an ending with no figure of hers,
she stays where the workings left her. The shopkeeper stands where the ending's figure for them says, from its day or,
with no day, from the ending's being fixed. test_figure.py's world: clear mornings on days 9 and 19."""
from dataclasses import replace
from typing import Any

from gotobeds_app.engine import FAR_POST, World, Endings, Reached, State, endings_from_data, post_on, seen_posts, shopkeeper_at, stands_at
from tests.marsh_contract.test_figure import nights, on, world

MOVES = {"walks_in": {"day": 15, "post": None}, "first_post": {"day": 15, "post": 1}, "back_step": {"day": 15, "post": 0},
         "stays": None}
SHOPKEEPER = {"who": "shopkeeper", "day": None, "post": 3}
ENDINGS: Endings = endings_from_data({"day": 5, "source": "draft", "endings": [
    {"id": id, "kind": "patron", "patrons": [p], "figures": [] if move is None else [{"who": "ebba", **move}], "source": "draft"}
    for (id, move), p in zip(MOVES.items(), "abcd")]})
WORLD = replace(world(), content=replace(world().content, endings=ENDINGS))
WORKED = nights(1, 2, 3, 4)
"""Four workings: the workings leave her at `FAR_POST - 2`."""


def _in(ending: str | None, day: int) -> State:
    state = on(day, *WORKED)
    return state if ending is None else replace(state, ending=Reached(ending, "patron", "light"))


def test_before_its_day_she_stays_where_the_workings_left_her() -> None:
    for ending in MOVES:
        assert seen_posts(_in(ending, 9), WORLD) == (FAR_POST - 2,) == (post_on(_in(ending, 9), 9),), ending


def test_from_its_day_she_stands_where_the_ending_puts_her() -> None:
    assert [stands_at(_in(e, 19), WORLD, 19) for e in MOVES] == [None, 1, 0, FAR_POST - 2]
    assert [seen_posts(_in(e, 19), WORLD) for e in MOVES] == [(), (1,), (), (FAR_POST - 2,)], "the back step is unseen"


def test_with_no_ending_fixed_a_move_in_the_content_changes_nothing() -> None:
    assert seen_posts(_in(None, 19), WORLD) == (FAR_POST - 2,)


def test_the_workings_count_is_untouched_by_the_ending() -> None:
    assert post_on(_in("walks_in", 19), 19) == FAR_POST - 2, "the riders and the readout keep to the workings"


def _with_shopkeeper(*figures: dict[str, Any]) -> tuple[World, State]:
    ends = endings_from_data({"day": 5, "source": "draft", "endings": [
        {"id": "x", "kind": "marsh", "patrons": [], "scenes": ["s"], "figures": list(figures), "source": "draft"}]})
    w = replace(WORLD, content=replace(WORLD.content, endings=ends))
    return w, replace(on(19, *WORKED), ending=Reached("x", "marsh", "light"))


def test_the_shopkeeper_stands_beside_ebba_or_in_her_place() -> None:
    w, state = _with_shopkeeper(SHOPKEEPER)
    assert shopkeeper_at(state, w, 19) == 3
    assert seen_posts(state, w) == (FAR_POST - 2, 3), "two shapes at two posts"
    w, state = _with_shopkeeper(SHOPKEEPER, {"who": "ebba", "day": 15, "post": None})
    assert seen_posts(state, w) == (3,), "the row puts the shopkeeper in her place"


def test_the_shopkeeper_is_drawn_only_while_the_ending_is_fixed_and_on_a_dated_figures_day() -> None:
    w, state = _with_shopkeeper(SHOPKEEPER)
    assert seen_posts(replace(state, ending=None), w) == (FAR_POST - 2,)
    w, dated = _with_shopkeeper({**SHOPKEEPER, "day": 30})
    assert seen_posts(dated, w) == (FAR_POST - 2,), "not before its day"
