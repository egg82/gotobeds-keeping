"""The winter passage (`api/views/days/passage.py`; docs/decisions/days.md, "Every played day is worth playing"): once an
ending is fixed, the pass from the ending day says the passage's lines after the composed line, and the composed line
leaves out the feasts the passage tells, by the passage's `feasts` field. Any other pass, or no ending, says none."""
from dataclasses import replace

from gotobeds_app import engine
from gotobeds_app.api.line_views import LineView
from gotobeds_app.api.views.days.passage import passage_lines
from gotobeds_app.api.views.days.passed import days_passed_line
from gotobeds_app.engine.endings.reached import Reached
from tests.api.days.test_days_passed import MET, PASSED, START, WORLD, count, frag, later, said

WINTER = 285
"""The first day the pass from the ending day passes."""
BROKER = Reached("the_broker", "mix", "memories")
ALLRIGHT = Reached("everyone_else", "everyone_else", "sleep")


def passage(ending: str) -> list[str]:
    return [x.line for x in next(p for p in PASSED.passages if p.ending == ending).lines]


def lines_for(days: range, ending: Reached | None) -> list[str]:
    after = replace(START, day=days.stop, ending=ending)
    return [x.id for x in passage_lines(after, WORLD, [engine.day_facts(after, WORLD, d) for d in days])]


def test_the_broker_pass_tells_its_feasts_in_the_passage_and_not_in_the_composed_line() -> None:
    days = range(WINTER, 366)
    feasts = frag(PASSED.feasts["two"], first="Christmas", last="Plough Monday")
    assert feasts in said(days, met=MET), "the control: with no ending fixed, both feasts are listed"
    assert "Christmas" not in said(days, met=MET, ending=BROKER)
    assert "Plough Monday" not in said(days, met=MET, ending=BROKER)
    assert lines_for(days, BROKER) == passage("the_broker")


def test_a_feast_the_passage_does_not_tell_is_still_listed() -> None:
    text = said(range(WINTER, 401), met=MET, ending=ALLRIGHT)
    assert frag(PASSED.feasts["many"], first="Christmas", last="Shrove Tuesday").lower() in text.lower()
    assert "Plough Monday" not in text
    told = said(range(WINTER, 401), met=MET, ending=replace(ALLRIGHT, id="the_broker"))
    assert frag(PASSED.feasts["two"], first="Candlemas", last="Shrove Tuesday").lower() in told.lower()


def test_no_passage_without_an_ending_or_on_a_later_pass() -> None:
    assert lines_for(range(WINTER, 366), None) == []
    assert lines_for(range(418, 419), Reached("spread_thin", "spread", "memories")) == []
    assert lines_for(range(WINTER, 302), Reached("sent_home", "patron", "memories")) == passage("sent_home")


def composed(days: range, ending: Reached | None) -> LineView:
    after = replace(START, day=days.stop, ending=ending)
    line = days_passed_line(after, WORLD, [engine.day_facts(after, WORLD, d) for d in days], len(days))
    assert line is not None
    return line


def test_the_composed_line_is_the_overview_when_a_passage_follows() -> None:
    sent_home = Reached("sent_home", "patron", "memories")
    text = said(range(WINTER, 302), met=MET, ending=sent_home)
    assert text.startswith(frag(str(PASSED.winter)).capitalize() + ".")
    assert "later" not in text.split(".")[0]


def test_a_pass_with_no_passage_keeps_its_count_for_an_opener() -> None:
    assert said(range(WINTER, 302), met=MET).startswith(later(count("days", 17)).rstrip("."))
    spread = Reached("spread_thin", "spread", "memories")
    assert said(range(418, 440), met=MET, ending=spread).startswith(later(count("days", 22)).rstrip("."))


def test_the_passage_pager_is_marked_by_a_field_on_the_composed_line_and_the_passage_lines() -> None:
    sent_home = Reached("sent_home", "patron", "memories")
    days = range(WINTER, 302)
    after = replace(START, day=days.stop, ending=sent_home)
    lines = passage_lines(after, WORLD, [engine.day_facts(after, WORLD, d) for d in days])
    assert lines and all(x.winter is True for x in lines)
    assert composed(days, sent_home).winter is True
    assert composed(days, None).winter is None, "the control: no ending, no passage"
