"""The street seeing the years spent (`engine/standing/years_line.py`): bands of the years spent, a `when` on them, and the
two limits on a line keyed on them: once a save, and at most one a played day."""
from dataclasses import replace
from typing import Any

import pytest

from gotobeds_app.content.checks import check_content
from gotobeds_app.engine import NO_CONTENT, Idle, Slot, State, Vignette, When, World, holds, request_lines, visit_from_data, years_band
from gotobeds_app.engine.counter.idle import closing, close
from gotobeds_app.engine.content.kinds.when_data import when_from_data
from tests.marsh_contract.build import calendar, on

FIRST = When(None, ("first", "plain"), years="spent")
PLAIN = When(None, ("plain",), years="spent")
W = World(calendar())


@pytest.mark.parametrize(("keepings", "band"), [((), "none"), ((1,), "first"), ((1, 2), "first"), ((1, 2, 3), "first"),
                                                 ((1, 2, 3, 4), "plain")])
def test_the_years_spent_stand_in_a_band(keepings: tuple[int, ...], band: str) -> None:
    """Keepings cost 3, 4, 5 and 6 years: 3 reaches first grey, 18 plainly grey."""
    assert years_band(on(10, keepings)) == band


def test_nothing_holds_on_a_save_that_has_spent_no_years() -> None:
    state = on(10, ())
    assert not holds(state, W, FIRST) and not holds(state, W, PLAIN)
    assert holds(on(10, (1,)), W, FIRST) and not holds(on(10, (1,)), W, PLAIN)
    assert holds(on(10, (1, 2, 3, 4)), W, PLAIN)


def test_once_a_line_keyed_on_the_years_came_today_none_holds_until_tomorrow() -> None:
    state = replace(on(10, (1, 2, 3, 4)), said=(("day:10", "a_line"),))
    assert not holds(state, W, FIRST) and not holds(state, W, PLAIN)
    assert holds(replace(state, day=11), W, PLAIN)


def test_a_when_on_years_is_read_from_data() -> None:
    assert when_from_data({"years": "spent", "is": ["plain"]}, "when") == PLAIN


NEWS: dict[str, Any] = {"id": "v", "villager": "p", "kind": "diagnosis", "source": "draft", "case": "c", "request": ["ask"],
                        "on_outcome": {"o": {"meets": "real_problem", "line": "done"}},
                        "news": [{"line": "grey", "when": {"years": "spent", "is": ["first", "plain"]}}, {"line": "plain"}]}


def test_a_news_candidate_keyed_on_the_years_is_said_once_a_save() -> None:
    visit = visit_from_data(NEWS)
    state = on(10, (1,))
    assert request_lines(state, W, visit) == ("ask", "grey")
    assert request_lines(replace(state, said=(("other", "grey"),)), W, visit) == ("ask", "plain")
    assert request_lines(on(10, ()), W, visit) == ("ask", "plain"), "no years spent, no line"


IDLE = Idle(2, (Vignette("p", "l_p", False, None, "draft"), Vignette("o", "l_o", True, None, "draft"),
                Vignette("g", "l_g", False, None, "draft", When(None, ("plain",), years="spent"), "ivy")), "draft")
IDLE_WORLD = World(calendar(), replace(NO_CONTENT, idle=IDLE))


def line_of(state: State, world: World) -> str:
    found = closing(state, world)
    assert found is not None
    return found.line


def test_a_closing_after_a_villager_waits_for_their_visit_and_a_drawn_vignette_is_never_written() -> None:
    state = replace(on(10, (1, 2, 3, 4)), slot=Slot.MORNING, hours_left=4)
    assert IDLE.pool(False, None) == (IDLE.vignettes[0],), "a closing is outside the bags"
    assert line_of(state, IDLE_WORLD) == "l_p", "ivy was not played in the slot"
    assert close(state, IDLE_WORLD).said == ()


def test_a_closing_takes_the_slot_instead_of_a_draw_once_a_save_and_once_a_day() -> None:
    free = replace(IDLE.vignettes[2], after=None)
    world = World(calendar(), replace(NO_CONTENT, idle=Idle(2, (*IDLE.vignettes[:2], free), "draft")))
    state = replace(on(10, (1, 2, 3, 4)), slot=Slot.MORNING, hours_left=4)
    assert line_of(state, world) == "l_g"
    closed = close(state, world)
    assert closed.said == (("day:10", "l_g"),) and closed.draws == state.draws, "written, and nothing drawn"
    assert line_of(closed, world) == "l_p", "said, so the bags carry on"
    assert line_of(replace(on(10, (1,)), slot=Slot.MORNING, hours_left=4), world) == "l_p", "first grey is not plain"


def test_a_closing_checks_refuse_a_when_that_is_not_on_the_years() -> None:
    bad = replace(IDLE.vignettes[2], when=When("x", ("open",)))
    def found(idle: Idle) -> set[tuple[str, str]]:
        return {(p.where, p.reason) for p in check_content(replace(NO_CONTENT, idle=idle), calendar(), {})}
    assert ("idle.vignettes[2].when", "not_years") in found(Idle(2, (*IDLE.vignettes[:2], bad), "draft"))
    assert not any(reason == "not_years" for _, reason in found(IDLE))
