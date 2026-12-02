"""Every ending states who stands on the causeway (`figures` on `story/endings.json`, `model_endings.py`): each a person,
a day (or none, from the ending's being fixed) and a post or none; Ebba stays where the gauge left her with no figure of
hers. The shipped window on its clear mornings after the ending day draws what each ending's scenes say."""
from dataclasses import replace
from typing import Any

import pytest

from gotobeds_app import engine
from gotobeds_app.content.endings.checks import check_endings
from gotobeds_app.engine import FAR_POST, ContentFormatError, Days, PlayedDay, Reached, Slot, State, endings_from_data
from gotobeds_app.services import shipped
from tests.ending_contract.build import DAY, ENDINGS
from tests.ending_contract.test_content import CALENDAR, CONTENT

ONE = {"id": "x", "kind": "patron", "patrons": ["a"], "source": "draft"}


def _one(ending: dict[str, Any]) -> dict[str, Any]:
    return {**ENDINGS, "endings": [ending]}


def _refused(ending: dict[str, Any]) -> tuple[str, str]:
    with pytest.raises(ContentFormatError) as raised:
        endings_from_data(_one(ending), "endings")
    return raised.value.where, raised.value.reason


def test_an_ending_that_leaves_its_figures_unstated_is_refused() -> None:
    assert _refused(ONE) == ("endings.endings[0].figures", "missing_field")
    assert _refused({**ONE, "figures": [{"who": "ebba", "day": DAY}]}) == ("endings.endings[0].figures[0].post", "missing_field")
    assert _refused({**ONE, "figures": [{"who": "ebba", "day": DAY, "post": -1}]}) == ("endings.endings[0].figures[0].post", "bad_value")
    assert _refused({**ONE, "figures": [{"who": "nobody", "day": DAY, "post": 1}]}) == ("endings.endings[0].figures[0].who", "bad_value")
    twice = {"who": "ebba", "day": DAY, "post": 1}
    assert _refused({**ONE, "figures": [twice, twice]}) == ("endings.endings[0].figures", "bad_value")


def test_a_figure_parses_as_a_post_or_off_the_causeway() -> None:
    figures = [endings_from_data(_one({**ONE, "figures": f})).endings[0].figures
               for f in ([], [{"who": "ebba", "day": DAY, "post": None}],
                         [{"who": "ebba", "day": DAY + 1, "post": 2}, {"who": "shopkeeper", "day": None, "post": 3}])]
    assert [[(s.who, s.day, s.post) for s in f] for f in figures] == [
        [], [("ebba", DAY, None)], [("ebba", DAY + 1, 2), ("shopkeeper", None, 3)]]


def test_a_figure_falls_on_or_after_the_ending_day_and_within_the_window() -> None:
    def problems(*figures: dict[str, int | None]) -> list[tuple[str, str]]:
        ends = endings_from_data({**ENDINGS, "endings": [{**e, "figures": [{"who": "ebba", **m}]}
                                                         for e, m in zip(ENDINGS["endings"], figures)]})
        placed = PlayedDay(DAY, {Slot.MORNING: ("s",), Slot.AFTERNOON: (), Slot.NIGHT: ()}, False, "draft")
        content = replace(CONTENT, days=Days((placed,), ()), endings=ends)
        return [(p.where, p.reason) for p in check_endings(content, CALENDAR)]
    assert problems({"day": DAY, "post": FAR_POST}, {"day": DAY + 9, "post": None}) == []
    assert problems({"day": DAY - 1, "post": 0}, {"day": DAY, "post": FAR_POST + 1}) == [
        ("endings.endings[0].figures[0].day", "before_ending"), ("endings.endings[1].figures[0].post", "bad_value")]


def _window(ending: str, day: int) -> tuple[int, ...]:
    lib = shipped()
    w = engine.World(lib.calendar, lib.content)
    endings = lib.content.endings
    assert endings is not None and w.calendar.facts(day).weather is None, "a clear morning, when the window shows her"
    kind = next(e.kind for e in endings.endings if e.id == ending)
    state = State(seed=0, day=day, slot=Slot.MORNING, hours_left=4, turn=0, ending=Reached(ending, kind, "light"))
    return engine.seen_posts(state, w)


@pytest.mark.parametrize(("ending", "day", "post"), [
    ("the_shop", 401, FAR_POST), ("nine_nights", 401, FAR_POST), ("everyone_else", 401, None),
    ("honest_prices", 401, None), ("something_new", 401, None), ("sent_home", 401, None), ("the_broker", 401, None),
    ("led_home", 429, None), ("boots_that_fit", 401, FAR_POST)])
def test_the_shipped_window_draws_what_each_ending_says(ending: str, day: int, post: int | None) -> None:
    """The shop: "on clear mornings Ebba is still out at the far post"; Nine nights: still out until the ninth morning;
    Everyone else is all right: the causeway empty from 9 March; Boots that fit: no nearer than the gauge left her; the
    rest: at the back step, or indoors."""
    assert _window(ending, day) == (() if post is None else (post,))


def test_the_marsh_walk_puts_the_shopkeeper_at_the_third_post_beside_where_the_gauge_left_ebba() -> None:
    assert _window("into_the_marsh", 401) == (FAR_POST, 3)
