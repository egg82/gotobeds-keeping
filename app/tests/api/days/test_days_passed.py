"""The shop's one line for days passed unplayed (`api/views/days/passed.py`; docs/decisions/days.md, "Every played day is
worth playing"): which fragment says each fact, keyed on event ids and counts, read off the shipped calendar and the
state after the command. Expected text is built from the fragment ids, so a wording change needs no edit here."""
from dataclasses import replace

from gotobeds_app import engine
from gotobeds_app.api.line_views import line_view
from gotobeds_app.api.views.days.passed import days_passed_line
from gotobeds_app.engine.content.kinds.days_passed import DaysPassed
from gotobeds_app.services import shipped

WORLD = shipped().world()


def _passed() -> DaysPassed:
    passed = WORLD.content.days_passed
    assert passed is not None
    return passed


PASSED = _passed()
START = engine.new_game(1, WORLD)
LADY_DAY = 52
"""Wednesday 25 March: day 1 is Monday 2 February."""


def frag(line: str, **fills: str) -> str:
    return "".join(s.text for s in line_view(WORLD.content, line, START, fills).spans)


def sentence(*parts: str) -> str:
    text = PASSED.joiner.join(parts)
    return f"{text[:1].upper()}{text[1:]}."


def opener(n: int) -> str:
    return sentence(frag(PASSED.one) if n == 1 else frag(PASSED.many, count=PASSED.number(n)))


def said(days: range, state: engine.State = START, **changes: object) -> str:
    after = replace(state, day=days.stop, **changes)
    line = days_passed_line(after, WORLD, [engine.day_facts(after, WORLD, d) for d in days])
    assert line is not None and line.id == "days_passed" and line.speaker.kind == "shop" and len(line.spans) == 1
    return line.spans[0].text


def has(text: str, part: str) -> bool:
    """`part` is said in `text`, capitalised where it opens a sentence."""
    return part in text or f"{part[:1].upper()}{part[1:]}" in text


def lines(event: str) -> dict[str, str]:
    return dict(next(e.lines for e in PASSED.events if e.event == event))


CARTER, CHALK, COBB = lines("carter"), lines("chalk"), lines("cobb")
MET = ("josiah", "cobb")


def test_no_days_and_no_fragments_say_nothing() -> None:
    assert days_passed_line(START, WORLD, []) is None
    bare = replace(WORLD, content=replace(WORLD.content, days_passed=None))
    assert days_passed_line(START, bare, [engine.day_facts(START, bare, 3)]) is None


def test_quiet_days_say_only_how_many() -> None:
    assert said(range(3, 4)) == opener(1)  # a Wednesday
    assert said(range(7, 9)) == opener(2)  # Sunday and Monday


def test_counts_are_said_in_words() -> None:
    assert [PASSED.number(n) for n in (1, 7, 20, 25, 99, 100, 145, 213)] == [
        "one", "seven", "twenty", "twenty-five", "ninety-nine", "one hundred", "one hundred and forty-five",
        "two hundred and thirteen"]


def test_the_carter_by_how_often_his_days_fell() -> None:
    assert said(range(2, 4), met=MET) == opener(2) + " " + sentence(frag(CARTER["one"], weekday="Tuesday"))
    assert has(said(range(9, 13), met=MET), frag(CARTER["two"], first="Tuesday", last="Friday"))
    assert has(said(range(8, 20), met=MET), frag(CARTER["many"]))


def test_the_carter_waits_until_he_is_met() -> None:
    assert said(range(2, 4)) == opener(2)


def test_the_chalk_moves_with_no_workings() -> None:
    one = said(range(5, 7))  # Friday and Saturday: the carter unmet, the chalk read
    assert one == opener(2) + " " + sentence(frag(CHALK["moved"], weekday="Saturday"))
    assert has(said(range(10, 21)), frag(CHALK["moved_every"], weekday="Saturday"))


def test_a_week_of_workings_stands_the_chalk_still() -> None:
    worked = replace(START, workings=((2, "keeping"), (3, "keeping")))
    assert said(range(5, 7), worked) == opener(2) + " " + sentence(frag(CHALK["still"], weekday="Saturday"))
    assert has(said(range(5, 14), worked), frag(CHALK["still_then_moved"], weekday="Saturday"))


def test_cobb_passes_by_a_moving_mark_once_met() -> None:
    assert said(range(4, 5)) == opener(1)  # a Thursday, Cobb unmet
    assert said(range(4, 5), met=MET) == opener(1) + " " + sentence(frag(COBB["idle"], weekday="Thursday"))
    assert has(said(range(10, 21), met=MET), frag(COBB["idle_every"], weekday="Thursday"))


def test_a_feast_among_the_days() -> None:
    assert said(range(LADY_DAY, LADY_DAY + 1)) == opener(1) + " " + sentence(frag(PASSED.feasts["only"], feast="Lady Day"))
    one = sentence(frag(PASSED.feasts["one"], feast="Lady Day"))
    assert said(range(LADY_DAY - 1, LADY_DAY + 1)) == opener(2) + " " + one  # Tuesday and Wednesday, the carter unmet
    assert has(said(range(1, LADY_DAY + 1)), frag(PASSED.feasts["two"], first="Candlemas", last="Lady Day"))
    assert has(said(range(1, LADY_DAY + 38)), frag(PASSED.feasts["many"], first="Candlemas", last="May Day"))


def test_fragments_pair_into_sentences_in_data_order() -> None:
    worked = said(range(2, 8), met=MET)  # Tuesday to Sunday: carter twice, Cobb on Thursday, the chalk on Saturday
    first = sentence(frag(CARTER["two"], first="Tuesday", last="Friday"), frag(CHALK["moved"], weekday="Saturday"))
    assert worked == " ".join([opener(6), first, sentence(frag(COBB["idle"], weekday="Thursday"))])


def test_every_chalk_reading_still_or_mixed() -> None:
    both = replace(START, workings=((2, "keeping"), (3, "keeping"), (9, "keeping"), (10, "keeping")))
    assert has(said(range(5, 14), both), frag(CHALK["still_every"], weekday="Saturday"))
    later = replace(START, workings=((9, "keeping"), (10, "keeping")))
    assert has(said(range(5, 14), later), frag(CHALK["mixed"], weekday="Saturday"))


def test_cobb_acting_on_one_thursday_is_left_to_his_scene() -> None:
    worked = replace(START, workings=((2, "keeping"), (3, "keeping")))  # Saturday 7 Feb stands still: he weighs on the 12th
    assert has(said(range(10, 28), worked, met=MET), frag(COBB["idle_some"], times="two", weekday="Thursday"))
    assert has(said(range(10, 21), worked, met=MET), frag(COBB["idle"], weekday="Thursday"))
