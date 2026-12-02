"""Every ending states where Ebba's figure goes (`ebba` on `story/endings.json`, `model_endings.py`): a move, a day and a
post or none, or null for staying where the gauge left her. The shipped window on its clear mornings after the ending day
draws what each ending's scenes say."""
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


def test_an_ending_that_leaves_ebba_unstated_is_refused() -> None:
    assert _refused(ONE) == ("endings.endings[0].ebba", "missing_field")
    assert _refused({**ONE, "ebba": {"day": DAY}}) == ("endings.endings[0].ebba.post", "missing_field")
    assert _refused({**ONE, "ebba": {"day": DAY, "post": -1}}) == ("endings.endings[0].ebba.post", "bad_value")


def test_a_move_parses_as_a_post_or_off_the_causeway() -> None:
    moves = [endings_from_data(_one({**ONE, "ebba": m})).endings[0].ebba
             for m in (None, {"day": DAY, "post": None}, {"day": DAY + 1, "post": 2})]
    assert [None if m is None else (m.day, m.post) for m in moves] == [None, (DAY, None), (DAY + 1, 2)]


def test_a_move_falls_on_or_after_the_ending_day_and_within_the_window() -> None:
    def problems(*moves: dict[str, int | None]) -> list[tuple[str, str]]:
        ends = endings_from_data({**ENDINGS, "endings": [{**e, "ebba": m} for e, m in zip(ENDINGS["endings"], moves)]})
        placed = PlayedDay(DAY, {Slot.MORNING: ("s",), Slot.AFTERNOON: (), Slot.NIGHT: ()}, False, "draft")
        content = replace(CONTENT, days=Days((placed,), ()), endings=ends)
        return [(p.where, p.reason) for p in check_endings(content, CALENDAR)]
    assert problems({"day": DAY, "post": FAR_POST}, {"day": DAY + 9, "post": None}) == []
    assert problems({"day": DAY - 1, "post": 0}, {"day": DAY, "post": FAR_POST + 1}) == [
        ("endings.endings[0].ebba.day", "before_ending"), ("endings.endings[1].ebba.post", "bad_value")]


def _window(ending: str, day: int) -> int | None:
    lib = shipped()
    w = engine.World(lib.calendar, lib.content)
    endings = lib.content.endings
    assert endings is not None and w.calendar.facts(day).weather is None, "a clear morning, when the window shows her"
    kind = next(e.kind for e in endings.endings if e.id == ending)
    state = State(seed=0, day=day, slot=Slot.MORNING, hours_left=4, turn=0, ending=Reached(ending, kind, "light"))
    return engine.seen_post(state, w)


@pytest.mark.parametrize(("ending", "day", "post"), [
    ("the_shop", 401, FAR_POST), ("nine_nights", 401, FAR_POST), ("everyone_else", 401, None),
    ("honest_prices", 401, None), ("something_new", 401, None), ("sent_home", 401, None), ("the_broker", 401, None),
    ("led_home", 429, None), ("boots_that_fit", 401, FAR_POST)])
def test_the_shipped_window_draws_what_each_ending_says(ending: str, day: int, post: int | None) -> None:
    """The shop: "on clear mornings Ebba is still out at the far post"; Nine nights: still out until the ninth morning;
    Everyone else is all right: the causeway empty from 9 March; Boots that fit: no nearer than the gauge left her; the
    rest: at the back step, or indoors."""
    assert _window(ending, day) == post
