"""Ebba's figure once an ending is fixed (`marsh/figure.py`, `stands_at`): from its move's day she stands where the
ending's fiction puts her, or nowhere on the causeway; before that day, or in an ending with no move, she stays where the
workings left her. test_figure.py's world: clear mornings on days 9 and 19."""
from dataclasses import replace

from gotobeds_app.engine import FAR_POST, Endings, Reached, State, endings_from_data, post_on, seen_post, stands_at
from tests.marsh_contract.test_figure import nights, on, world

MOVES = {"walks_in": {"day": 15, "post": None}, "first_post": {"day": 15, "post": 1}, "back_step": {"day": 15, "post": 0},
         "stays": None}
ENDINGS: Endings = endings_from_data({"day": 5, "source": "draft", "endings": [
    {"id": id, "kind": "patron", "patrons": [p], "ebba": move, "source": "draft"}
    for (id, move), p in zip(MOVES.items(), "abcd")]})
WORLD = replace(world(), content=replace(world().content, endings=ENDINGS))
WORKED = nights(1, 2, 3, 4)
"""Four workings: the workings leave her at `FAR_POST - 2`."""


def _in(ending: str | None, day: int) -> State:
    state = on(day, *WORKED)
    return state if ending is None else replace(state, ending=Reached(ending, "patron", "light"))


def test_before_its_day_she_stays_where_the_workings_left_her() -> None:
    for ending in MOVES:
        assert seen_post(_in(ending, 9), WORLD) == FAR_POST - 2 == post_on(_in(ending, 9), 9), ending


def test_from_its_day_she_stands_where_the_ending_puts_her() -> None:
    assert [stands_at(_in(e, 19), WORLD, 19) for e in MOVES] == [None, 1, 0, FAR_POST - 2]
    assert [seen_post(_in(e, 19), WORLD) for e in MOVES] == [None, 1, None, FAR_POST - 2], "the back step is unseen"


def test_with_no_ending_fixed_a_move_in_the_content_changes_nothing() -> None:
    assert seen_post(_in(None, 19), WORLD) == FAR_POST - 2


def test_the_workings_count_is_untouched_by_the_ending() -> None:
    assert post_on(_in("walks_in", 19), 19) == FAR_POST - 2, "the riders and the readout keep to the workings"
