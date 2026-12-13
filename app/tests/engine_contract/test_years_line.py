"""The street seeing the years spent (`engine/standing/years_line.py`): bands of the years spent, a `when` on them, and the
two limits on a line keyed on them: once a save, and at most one a played day."""
from dataclasses import replace
from typing import Any

import pytest

from gotobeds_app.content.checks import check_content
from gotobeds_app.engine import (NO_CONTENT, ContentFormatError, Idle, News, Slot, State, Vignette, Villager, When, World, holds, request_lines,
                                 villager_from_data, visit_from_data, years_band)
from gotobeds_app.engine.counter.idle import closing, close
from gotobeds_app.engine.content.kinds.when_data import when_from_data
from tests.marsh_contract.build import calendar, on

FIRST = When(None, ("first", "plain"), years="spent")
PLAIN = When(None, ("plain",), years="spent")
W = World(calendar())


@pytest.mark.parametrize(("keepings", "band"), [((), "none"), ((1,), "first"), ((1, 2), "second"), ((1, 2, 3), "third"),
                                                 ((1, 2, 3, 4), "plain")])
def test_the_years_spent_stand_in_a_band(keepings: tuple[int, ...], band: str) -> None:
    """Keepings cost 3, 4, 5 and 6 years: each keeping's running total (3, 7, 12, 18) opens the next band."""
    assert years_band(on(10, keepings), W) == band


def test_nothing_holds_on_a_save_that_has_spent_no_years() -> None:
    state = on(10, ())
    assert not holds(state, W, FIRST) and not holds(state, W, PLAIN)
    assert holds(on(10, (1,)), W, FIRST) and not holds(on(10, (1,)), W, PLAIN)
    assert holds(on(10, (1, 2, 3, 4)), W, PLAIN)


def test_once_a_line_keyed_on_the_years_was_shown_today_none_holds_until_tomorrow() -> None:
    state = replace(on(10, (1, 2, 3, 4)), said=(("g", "l_g", 10),))
    assert not holds(state, IDLE_WORLD, FIRST) and not holds(state, IDLE_WORLD, PLAIN)
    assert holds(replace(state, day=11), IDLE_WORLD, PLAIN)
    other = replace(state, said=(("v", "unrelated", 10),))
    assert holds(other, IDLE_WORLD, PLAIN), "a line not keyed on the years does not count"


def test_a_when_on_years_is_read_from_data() -> None:
    assert when_from_data({"years": "spent", "is": ["plain"]}, "when") == PLAIN


NEWS: dict[str, Any] = {"id": "v", "villager": "p", "kind": "diagnosis", "source": "draft", "case": "c", "request": ["ask"],
                        "on_outcome": {"o": {"meets": "real_problem", "line": "done"}},
                        "news": [{"line": "grey", "when": {"years": "spent", "is": ["first", "plain"]}}, {"line": "plain"}]}


def test_a_news_candidate_keyed_on_the_years_is_said_once_a_save() -> None:
    visit = visit_from_data(NEWS)
    state = on(10, (1,))
    assert request_lines(state, W, visit) == ("ask", "grey")
    assert request_lines(replace(state, said=(("other", "grey", 9),)), W, visit) == ("ask", "plain")
    assert request_lines(on(10, ()), W, visit) == ("ask", "plain"), "no years spent, no line"


IDLE = Idle(2, (Vignette("p", "l_p", False, None, "draft"), Vignette("o", "l_o", True, None, "draft"),
                Vignette("g", "l_g", False, None, "draft", when=When(None, ("plain",), years="spent"), after="ivy")), "draft")
IDLE_WORLD = World(calendar(), replace(NO_CONTENT, idle=IDLE))


def line_of(state: State, world: World) -> str:
    found = closing(state, world)
    assert found is not None
    return found.line


def test_a_closing_after_a_villager_waits_for_their_visit_and_a_drawn_vignette_is_written_for_the_years_bag() -> None:
    state = replace(on(10, (1, 2, 3, 4)), slot=Slot.MORNING, hours_left=4)
    assert IDLE.pool(False, None) == (IDLE.vignettes[0],), "a closing is outside the bags"
    assert line_of(state, IDLE_WORLD) == "l_p", "ivy was not played in the slot"
    assert close(state, IDLE_WORLD).said == (("p", "l_p", 10),)


def test_a_closing_takes_the_slot_instead_of_a_draw_once_a_save_and_once_a_day() -> None:
    free = replace(IDLE.vignettes[2], after=None)
    world = World(calendar(), replace(NO_CONTENT, idle=Idle(2, (*IDLE.vignettes[:2], free), "draft")))
    state = replace(on(10, (1, 2, 3, 4)), slot=Slot.MORNING, hours_left=4)
    assert line_of(state, world) == "l_g"
    closed = close(state, world)
    assert closed.said == (("g", "l_g", 10),) and closed.draws == state.draws, "written, and nothing drawn"
    assert line_of(closed, world) == "l_p", "said, so the bags carry on"
    assert line_of(replace(on(10, (1,)), slot=Slot.MORNING, hours_left=4), world) == "l_p", "first grey is not plain"


def test_a_closing_checks_refuse_a_when_that_is_not_on_the_years() -> None:
    bad = replace(IDLE.vignettes[2], when=When("x", ("open",)))
    def found(idle: Idle) -> set[tuple[str, str]]:
        return {(p.where, p.reason) for p in check_content(replace(NO_CONTENT, idle=idle), calendar(), {})}
    assert ("idle.vignettes[2].when", "not_years") in found(Idle(2, (*IDLE.vignettes[:2], bad), "draft"))
    assert not any(reason == "not_years" for _, reason in found(IDLE))


def speaker_world() -> World:
    """A villager `p` whose own candidates come before every news-bearing visit of theirs."""
    own = (News("p_grey", When(None, ("first", "plain"), years="spent")),)
    return World(calendar(), replace(NO_CONTENT, villagers=(Villager("p", "P", "regular", None, "draft", (), own),)))


def test_a_villagers_own_news_comes_before_a_visits_and_is_said_once_a_save() -> None:
    world, visit = speaker_world(), visit_from_data({**NEWS, "news": [{"line": "plain"}]})
    state = on(10, (1,))
    assert request_lines(state, world, visit) == ("ask", "p_grey")
    assert request_lines(replace(state, said=(("other", "p_grey", 9),)), world, visit) == ("ask", "plain")
    assert request_lines(on(10, ()), world, visit) == ("ask", "plain"), "no years, no line"
    bare = visit_from_data({k: v for k, v in NEWS.items() if k != "news"})
    assert request_lines(state, world, bare) == ("ask",), "a visit with no news of its own takes none"


def test_a_villagers_news_is_refused_without_a_when_and_read_from_data() -> None:
    row = {"id": "p", "name": "P", "role": "regular", "source": "draft"}
    got = villager_from_data({**row, "news": [{"line": "l", "when": {"years": "spent", "is": ["plain"]}, "tag": "ordinary"}]})
    assert got.news == (News("l", PLAIN, "ordinary"),)
    with pytest.raises(ContentFormatError) as raised:
        villager_from_data({**row, "news": [{"line": "l", "tag": "ordinary"}]})
    assert (raised.value.where, raised.value.reason) == ("news[0].when", "missing_field")
    with pytest.raises(ContentFormatError) as raised:
        villager_from_data({**row, "news": [{"line": "l", "when": {"years": "spent", "is": ["plain"]}}]})
    assert (raised.value.where, raised.value.reason) == ("news[0].tag", "missing_field")
    with pytest.raises(ContentFormatError) as raised:
        villager_from_data({**row, "news": [{"line": "l", "when": {"years": "spent", "is": ["plain"]}, "tag": "idle"}]})
    assert (raised.value.where, raised.value.reason) == ("news[0].tag", "bad_value")
