"""The winter passage (`api/views/days/passage.py`; docs/decisions/days.md, "Every played day is worth playing"): once an
ending is fixed, the pass from the ending day says the passage's lines after the composed line, and the composed line
leaves out the feasts the passage tells, by the passage's `feasts` field. Any other pass, or no ending, says none."""
from dataclasses import replace

from gotobeds_app import engine
from gotobeds_app.api.views.days.passage import passage_lines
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
    assert frag(PASSED.feasts["two"], first="Candlemas", last="Shrove Tuesday").lower() in text.lower()
    assert "Christmas" not in text and "Plough Monday" not in text
    told = said(range(WINTER, 401), met=MET, ending=replace(ALLRIGHT, id="the_broker"))
    assert frag(PASSED.feasts["two"], first="Candlemas", last="Shrove Tuesday").lower() in told.lower()


def test_no_passage_without_an_ending_or_on_a_later_pass() -> None:
    assert lines_for(range(WINTER, 366), None) == []
    assert lines_for(range(418, 419), Reached("spread_thin", "spread", "memories")) == []
    assert lines_for(range(WINTER, 302), Reached("sent_home", "patron", "memories")) == passage("sent_home")


def test_the_composed_line_comes_first_with_its_opener() -> None:
    text = said(range(WINTER, 302), met=MET, ending=Reached("sent_home", "patron", "memories"))
    assert text.startswith(later(count("days", 17)).rstrip("."))
