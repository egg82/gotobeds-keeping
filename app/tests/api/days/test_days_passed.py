"""The shop's one line for days passed unplayed (`api/views/days/passed.py`; docs/decisions/days.md, "Every played day is
worth playing"): which fragment says each fact, keyed on event ids and counts, read off the shipped calendar and the
state after the command. Expected text is built from the fragment ids, so a wording change needs no edit here.

Day 1 is Monday 2 February: Tuesdays and Fridays are the carter's, Thursdays Cobb's, Saturdays the chalk's; Wednesdays,
Sundays and Mondays carry no event outside the nine nights and the May fair."""
from dataclasses import replace

from gotobeds_app import engine
from gotobeds_app.api.line_views import line_view
from gotobeds_app.api.views.days.passed import days_passed_line
from gotobeds_app.engine.content.kinds.days_passed import DaysPassed
from gotobeds_app.engine.endings.reached import Reached
from gotobeds_app.engine.state import Hung
from gotobeds_app.services import shipped

WORLD = shipped().world()


def _passed() -> DaysPassed:
    passed = WORLD.content.days_passed
    assert passed is not None
    return passed


PASSED = _passed()
START = engine.new_game(1, WORLD)
LADY_DAY = 52
"""Wednesday 25 March."""
CANDLEMAS_TUESDAY = 366
"""Tuesday 2 February the next year: a feast on the carter's day."""


def frag(line: str, **fills: str) -> str:
    return "".join(s.text for s in line_view(WORLD.content, line, START, fills).spans)


def sentence(*parts: str) -> str:
    text = PASSED.joiner.join(parts)
    return f"{text[:1].upper()}{text[1:]}."


def count(case: str, n: int = 0) -> str:
    return frag(PASSED.counts[case], count=PASSED.number(n))


def said(days: range, state: engine.State = START, **changes: object) -> str:
    after = replace(state, day=days.stop, **changes)
    line = days_passed_line(after, WORLD, [engine.day_facts(after, WORLD, d) for d in days])
    assert line is not None and line.id == "days_passed" and line.speaker.kind == "shop" and len(line.spans) == 1
    return line.spans[0].text


def lines(event: str) -> dict[str, str]:
    return dict(next(e.lines for e in PASSED.events if e.event == event))


CARTER, CHALK, COBB = lines("carter"), lines("chalk"), lines("cobb")
MET = ("josiah", "cobb")
WORKED = replace(START, workings=((9, "keeping"), (10, "keeping")))
"""Two workings in the week before Saturday 14 February, so that reading stands still."""


def test_no_days_and_no_fragments_say_nothing() -> None:
    assert days_passed_line(START, WORLD, []) is None
    bare = replace(WORLD, content=replace(WORLD.content, days_passed=None))
    assert days_passed_line(START, bare, [engine.day_facts(START, bare, 3)]) is None


def test_only_days_with_no_event_are_quiet() -> None:
    assert said(range(3, 4)) == sentence(count("day_quiet"))  # a Wednesday
    assert said(range(7, 9)) == sentence(count("days_quiet", 2))  # Sunday and Monday
    assert said(range(4, 5)) == sentence(count("day"))  # a Thursday, Cobb unmet: nothing said, but not quiet
    assert said(range(2, 4)) == sentence(count("days", 2))  # the carter's Tuesday, the carter unmet


def test_counts_are_said_in_words() -> None:
    assert [PASSED.number(n) for n in (1, 7, 20, 25, 99, 100, 145, 213)] == [
        "one", "seven", "twenty", "twenty-five", "ninety-nine", "one hundred", "one hundred and forty-five",
        "two hundred and thirteen"]


def test_months_round_half_up_and_say_nearly_when_short_and_over_a_week_past() -> None:
    assert [PASSED.months(n) for n in (31, 37, 38, 42, 45, 46, 60, 61, 67, 68, 127, 145, 152)] == [
        (1, ""), (1, ""), (1, "over"), (1, "over"), (1, "over"), (2, "nearly"), (2, "nearly"), (2, ""), (2, ""),
        (2, "over"), (4, ""), (5, "nearly"), (5, "")]
    assert said(range(90, 132)) == sentence(count("month_over"))  # 42 days with no feast among them
    assert said(range(8, 76)).startswith(sentence(count("months_over", 2)))  # 68 days
    assert said(range(8, 38)).startswith(count("days", 30).capitalize())  # thirty days is still days
    assert said(range(90, 121)) == sentence(count("month"))  # 31 days, the chalk moving every week
    assert said(range(8, 69)).startswith(sentence(count("months", 2)))  # 61 days
    assert said(range(8, 68)).startswith(sentence(count("nearly_months", 2)))  # 60 days


def test_the_ruled_long_example() -> None:
    feasts = sentence(frag(PASSED.feasts["many"], first="Candlemas", last="Midsummer Eve"))
    assert said(range(1, 146), met=MET) == sentence(count("nearly_months", 5)) + " " + feasts


def test_the_carter_by_how_often_his_days_fell() -> None:
    assert said(range(2, 4), met=MET) == sentence(count("days", 2)) + " " + sentence(frag(CARTER["one"], weekday="Tuesday"))
    many = said(range(22, 34), met=("josiah",))  # 12 days, one Saturday: the carter and the chalk, Cobb unmet
    assert many == sentence(count("days", 12)) + " " + sentence(frag(CARTER["many"]),
                                                                 frag(CHALK["moved"], weekday="Saturday"))


def test_cobb_is_the_second_sentence_and_the_carter_drops() -> None:
    assert said(range(4, 5), met=MET) == sentence(count("day")) + " " + sentence(frag(COBB["idle"], weekday="Thursday"))
    two = said(range(9, 13), met=MET)  # Tuesday to Friday: the carter twice, Cobb on Thursday, no chalk
    assert two == sentence(count("days", 4)) + " " + sentence(frag(COBB["idle"], weekday="Thursday"))
    feast = said(range(LADY_DAY - 5, LADY_DAY + 2), met=MET)  # Friday to Thursday: the feast and the chalk join the count
    run = PASSED.listed([count("days", 7), frag(PASSED.feasts["one"], feast="Lady Day"), frag(CHALK["moved"], weekday="Saturday")])
    assert feast == sentence(run) + " " + sentence(frag(COBB["idle"], weekday="Thursday"))
    every = said(range(17, 28), met=("cobb",))  # the carter unmet: the chalk and Cobb on both Thursdays
    assert every == " ".join([sentence(count("days", 11), frag(CHALK["moved_every"], weekday="Saturday")),
                              sentence(frag(COBB["idle_every"], weekday="Thursday"))])


def test_cobb_acting_on_a_thursday_is_left_to_his_scene() -> None:
    weighs = replace(START, workings=((2, "keeping"), (3, "keeping")))  # Saturday 7 Feb stands still: he weighs on the 12th
    assert said(range(11, 12), weighs, met=MET) == sentence(count("day"))


def test_the_chalk_by_its_readings() -> None:
    assert said(range(5, 7)) == sentence(count("days", 2)) + " " + sentence(frag(CHALK["moved"], weekday="Saturday"))
    assert said(range(12, 15), WORKED) == sentence(count("days", 3)) + " " + sentence(frag(CHALK["still"], weekday="Saturday"))
    shrove = frag(PASSED.feasts["one"], feast="Shrove Tuesday")
    assert said(range(12, 22), WORKED).endswith(" " + sentence(shrove, frag(CHALK["still_then_moved"], weekday="Saturday")))
    both = replace(START, workings=((2, "keeping"), (3, "keeping"), (9, "keeping"), (10, "keeping")))
    assert said(range(5, 15), both).endswith(" " + sentence(frag(CHALK["still_every"], weekday="Saturday")))
    assert said(range(5, 15), WORKED).endswith(" " + sentence(frag(CHALK["mixed"], weekday="Saturday")))


NAMED = replace(WORKED, learned=(("list_lettice", 11),))
"""The same week as `WORKED`, with a name written on Ebba's list on day 11 (Thursday)."""


def test_a_name_that_moved_the_mark_has_its_own_chalk_case() -> None:
    named = said(range(12, 15), NAMED)
    assert named == sentence(count("days", 3)) + " " + sentence(frag(CHALK["named"], weekday="Saturday"))
    assert said(range(12, 15), WORKED) == sentence(count("days", 3)) + " " + sentence(frag(CHALK["still"], weekday="Saturday"))


def test_a_long_pass_keeps_the_feasts_and_a_chalk_that_stood_still() -> None:
    shrove = frag(PASSED.feasts["one"], feast="Shrove Tuesday")
    assert said(range(8, 24), met=MET) == sentence(count("days", 16)) + " " + sentence(shrove)  # carter and Cobb dropped, the mark always moved
    still = said(range(8, 24), WORKED, met=MET)
    assert still == sentence(count("days", 16)) + " " + sentence(shrove, frag(CHALK["still_then_moved"], weekday="Saturday"))
    assert said(range(90, 106), met=MET) == sentence(count("days", 16))  # no feast, nothing stood still


def test_a_feast_among_the_days() -> None:
    assert said(range(LADY_DAY, LADY_DAY + 1)) == sentence(frag(PASSED.feasts["only_quiet"], feast="Lady Day"))
    tuesday = said(range(CANDLEMAS_TUESDAY, CANDLEMAS_TUESDAY + 1))
    assert tuesday == sentence(frag(PASSED.feasts["only"], feast="Candlemas"))
    one = frag(PASSED.feasts["one"], feast="Lady Day")
    assert said(range(LADY_DAY - 1, LADY_DAY + 1)) == sentence(count("days", 2)) + " " + sentence(one)  # Tue and Wed
    assert sentence(frag(PASSED.feasts["many"], first="Candlemas", last="Lady Day")) in said(range(1, LADY_DAY + 1))
    assert frag(PASSED.feasts["two"], first="Lady Day", last="Easter Sunday") in said(range(LADY_DAY, 64))


def test_three_fragments_put_the_feast_with_the_count() -> None:
    seven = said(range(LADY_DAY - 5, LADY_DAY + 2), met=("josiah",))  # Friday to Thursday, Cobb unmet
    assert seven == " ".join([sentence(count("days", 7), frag(PASSED.feasts["one"], feast="Lady Day")),
                              sentence(frag(CARTER["two"], first="Friday", last="Tuesday"),
                                       frag(CHALK["moved"], weekday="Saturday"))])


def test_never_more_than_two_sentences() -> None:
    for start in range(2, 60, 4):
        for n in (1, 2, 3, 5, 7, 10, 14, 15, 20, 31, 60):
            for state in (START, WORKED):
                text = said(range(start, start + n), state, met=MET)
                assert text.count(". ") <= 1, (start, n, text)


def test_once_an_ending_is_fixed_rings_due_among_the_days_hold_in_place_of_the_chalk() -> None:
    fixed = replace(WORKED, ending=Reached("nine_nights", "single", "plain"))
    shrove = frag(PASSED.feasts["one"], feast="Shrove Tuesday")
    one, two = (Hung("sedge_ferry", 15),), (Hung("sedge_ferry", 15), Hung("sedge_alms", 19), Hung("moss", None))
    held = said(range(8, 24), fixed, met=MET, wall=one)
    assert held == sentence(count("days", 16)) + " " + sentence(shrove, frag(PASSED.rings["one"]))
    assert said(range(8, 24), fixed, met=MET, wall=two).endswith(sentence(shrove, frag(PASSED.rings["many"]))[1:])
    assert said(range(8, 24), WORKED, met=MET, wall=two).endswith(frag(CHALK["still_then_moved"], weekday="Saturday") + ".")
    assert said(range(8, 24), fixed, met=MET, wall=(Hung("sedge_ferry", 40),)) == sentence(count("days", 16)) + " " + sentence(
        shrove, frag(CHALK["still_then_moved"], weekday="Saturday"))  # due after the days: the chalk stays
