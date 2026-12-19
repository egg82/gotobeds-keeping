"""The shop's one line for days passed unplayed (`api/views/days/passed.py`; docs/decisions/days.md, "Every played day is
worth playing"): which fragment says each fact, keyed on event ids and counts, read off the shipped calendar and the
state after the command. Expected text is built from the fragment ids, so a wording change needs no edit here.

Day 1 is Monday 2 February: Tuesdays and Fridays are the carter's, Thursdays Cobb's, Saturdays the chalk's; Wednesdays,
Sundays and Mondays carry no event outside the nine nights and the May fair."""
from dataclasses import replace

from gotobeds_app import engine
from gotobeds_app.api.line_views import line_view
from gotobeds_app.api.views.days.passed import bagged, days_passed_line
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
    """The fragment with `fills` said and every other filled span as authored, which these tests compare against."""
    authored = {s.fills: s.text for ln in WORLD.content.lines if ln.id == line for s in ln.spans if s.fills}
    return "".join(s.text for s in line_view(WORLD.content, line, START, {**authored, **fills}).spans)


def sentence(*parts: str) -> str:
    text = PASSED.joiner.join(parts)
    return f"{text[:1].upper()}{text[1:]}."


def later(opener: str, *sentences: str | list[str]) -> str:
    """The line: `opener` as a sentence of its own, then each of `sentences` given as one fragment or a list the shop lists."""
    return " ".join(sentence(x) for x in [opener, *(s if isinstance(s, str) else PASSED.listed(s) for s in sentences)])


def count(case: str, n: int = 0, weekday: str = "") -> str:
    return frag(PASSED.counts[case], count=PASSED.number(n), weekday=weekday)


def said(days: range, state: engine.State = START, later: int | None = None, **changes: object) -> str:
    """The line for `days`, `later` days before play lands (by default as a wait counts: the days passed)."""
    after = replace(state, day=days.stop, **changes)
    line = days_passed_line(after, WORLD, [engine.day_facts(after, WORLD, d) for d in days], len(days) if later is None else later)
    assert line is not None and line.id == "days_passed" and line.speaker.kind == "shop" and len(line.spans) == 1
    return line.spans[0].text


def at(event: str, case: str, days: range, **fills: str) -> str:
    """The event's fragment for `case`: the wording its bag gives the first of `days` the event fell on."""
    e = next(x for x in PASSED.events if x.event == event)
    first = next(d for d in days if any(m.id == event for m in engine.day_facts(START, WORLD, d).events))
    return frag(bagged(START, e, case, first), **fills)


MET = ("josiah", "cobb")
WORKED = replace(START, workings=((9, "keeping"), (10, "keeping")))
"""Two workings in the week before Saturday 14 February, so that reading stands still."""


def test_no_days_and_no_fragments_say_nothing() -> None:
    assert days_passed_line(START, WORLD, [], 1) is None
    bare = replace(WORLD, content=replace(WORLD.content, days_passed=None))
    assert days_passed_line(START, bare, [engine.day_facts(START, bare, 3)], 1) is None


def test_only_days_with_no_event_are_quiet() -> None:
    assert said(range(3, 4)) == later(count("day"))  # a Wednesday: the next day is never called quiet
    assert said(range(7, 9)) == later(count("days_quiet", 2))  # Sunday and Monday
    assert said(range(4, 5)) == later(count("day"))  # a Thursday, Cobb unmet: nothing said, but not quiet
    assert said(range(2, 4)) == later(count("days", 2))  # the carter's Tuesday, the carter unmet


def test_the_quiet_opener_counts_the_days_that_went_unplayed() -> None:
    assert said(range(3, 4), later=2) == later(count("day_quiet", weekday="Wednesday"))  # one unplayed Wednesday: "A quiet Wednesday has passed."
    assert said(range(7, 9), later=3) == later(count("days_quiet", 2))  # two unplayed, three by the date
    assert said(range(3, 4), later=2).startswith("A quiet Wednesday has passed.")
    assert said(range(7, 9), later=3).startswith("Two quiet days have passed.")
    assert said(range(9, 10), later=2) == later(count("days", 2))  # not quiet: the plain form counts the date difference


def test_a_skip_counts_the_date_difference_so_monday_to_saturday_is_five_days_later() -> None:
    skipped = said(range(9, 13), later=5)  # Tuesday to Friday skipped, the carter and Cobb unmet
    assert skipped == later(count("days", 5))
    assert said(range(9, 10), later=2) == later(count("days", 2))  # one skipped day is two days later
    assert said(range(9, 10), later=1) == later(count("day"))  # a wait's one passing day lands on the next


def test_counts_are_said_in_words() -> None:
    assert [PASSED.number(n) for n in (1, 7, 20, 25, 99, 100, 145, 213)] == [
        "one", "seven", "twenty", "twenty-five", "ninety-nine", "one hundred", "one hundred and forty-five",
        "two hundred and thirteen"]


def test_months_round_half_up_and_say_nearly_when_short_and_over_a_week_past() -> None:
    assert [PASSED.months(n) for n in (31, 37, 38, 42, 45, 46, 60, 61, 67, 68, 127, 145, 152)] == [
        (1, ""), (1, ""), (1, "over"), (1, "over"), (1, "over"), (2, "nearly"), (2, "nearly"), (2, ""), (2, ""),
        (2, "over"), (4, ""), (5, "nearly"), (5, "")]
    assert said(range(90, 132)) == later(count("month_over"))  # 42 days with no feast among them
    assert said(range(8, 76)).startswith(count("months_over", 2).capitalize())  # 68 days
    assert said(range(8, 38)).startswith(count("days", 30).capitalize())  # thirty days is still days
    assert said(range(90, 121)) == later(count("month"))  # 31 days, the chalk moving every week
    assert said(range(8, 69)).startswith(count("months", 2).capitalize())  # 61 days
    assert said(range(8, 68)).startswith(count("nearly_months", 2).capitalize())  # 60 days


def test_the_ruled_long_example() -> None:
    assert said(range(1, 146), met=MET) == later(count("nearly_months", 5), frag(PASSED.feasts["many"], first="Candlemas", last="Midsummer Eve"))


def test_the_carter_by_how_often_his_days_fell() -> None:
    assert said(range(2, 4), met=MET) == later(count("days", 2), at("carter", "one", range(2, 4), weekday="Tuesday"))
    many = said(range(22, 34), met=("josiah",))  # 12 days, one Saturday: the carter and the chalk, Cobb unmet
    assert many == later(count("days", 12), at("carter", "many", range(22, 34)), at("chalk", "moved", range(22, 34), weekday="Saturday"))


def test_cobb_is_the_second_sentence_and_the_carter_drops() -> None:
    assert said(range(4, 5), met=MET) == later(count("day"), at("cobb", "idle", range(4, 5), weekday="Thursday"))
    two = said(range(9, 13), met=MET)  # Tuesday to Friday: the carter twice, Cobb on Thursday, no chalk
    assert two == later(count("days", 4), at("cobb", "idle", range(9, 13), weekday="Thursday"))
    feast = said(range(LADY_DAY - 5, LADY_DAY + 2), met=MET)  # Friday to Thursday: the feast, then the chalk, then Cobb
    assert feast == later(count("days", 7), frag(PASSED.feasts["one"], feast="Lady Day"),
                          at("chalk", "moved", range(LADY_DAY - 5, LADY_DAY + 2), weekday="Saturday"),
                          at("cobb", "idle", range(LADY_DAY - 5, LADY_DAY + 2), weekday="Thursday"))
    every = said(range(17, 28), met=("cobb",))  # the carter unmet: the chalk and Cobb on both Thursdays
    assert every == later(count("days", 11), at("cobb", "idle_every", range(17, 28), weekday="Thursday"), at("chalk", "moved_every", range(17, 28), weekday="Saturday"))


def test_two_single_days_are_said_in_calendar_order() -> None:
    thursday_first = said(range(4, 7), met=MET)  # Thursday, Friday, Saturday
    assert thursday_first == later(count("days", 3), at("cobb", "idle", range(4, 7), weekday="Thursday"), at("chalk", "moved", range(4, 7), weekday="Saturday"))
    saturday_first = said(range(6, 12), met=MET)  # Saturday to Thursday: the Thursday is the later one
    assert saturday_first == later(count("days", 6), at("chalk", "moved", range(6, 12), weekday="Saturday"), at("cobb", "idle", range(6, 12), weekday="Thursday"))
    assert saturday_first.index("On Saturday") < saturday_first.index("On Thursday")


def test_cobb_acting_on_a_thursday_is_left_to_his_scene() -> None:
    weighs = replace(START, workings=((2, "keeping"), (3, "keeping")))  # Saturday 7 Feb stands still: he weighs on the 12th
    assert said(range(11, 12), weighs, met=MET) == later(count("day"))


def test_the_chalk_by_its_readings() -> None:
    assert said(range(5, 7)) == later(count("days", 2), at("chalk", "moved", range(5, 7), weekday="Saturday"))
    assert said(range(12, 15), WORKED) == later(count("days", 3), at("chalk", "still", range(12, 15), weekday="Saturday"))
    shrove = frag(PASSED.feasts["one"], feast="Shrove Tuesday")
    assert said(range(12, 22), WORKED).endswith(" ".join([sentence(shrove), sentence(at("chalk", "still_then_moved", range(12, 22), weekday="Saturday"))]))
    both = replace(START, workings=((2, "keeping"), (3, "keeping"), (9, "keeping"), (10, "keeping")))
    assert said(range(5, 15), both).endswith(sentence(at("chalk", "still_every", range(5, 15), weekday="Saturday")))
    assert said(range(5, 15), WORKED).endswith(sentence(at("chalk", "mixed", range(5, 15), weekday="Saturday")))


NAMED = replace(WORKED, learned=(("list_lettice", 11),))
"""The same week as `WORKED`, with a name written on Ebba's list on day 11 (Thursday)."""


def test_a_name_that_moved_the_mark_has_its_own_chalk_case() -> None:
    named = said(range(12, 15), NAMED)
    assert named == later(count("days", 3), at("chalk", "named", range(12, 15), weekday="Saturday"))
    assert said(range(12, 15), WORKED) == later(count("days", 3), at("chalk", "still", range(12, 15), weekday="Saturday"))


def test_a_long_pass_keeps_the_feasts_and_a_chalk_that_stood_still() -> None:
    shrove = frag(PASSED.feasts["one"], feast="Shrove Tuesday")
    assert said(range(8, 24), met=MET) == later(count("days", 16), shrove)  # carter and Cobb dropped, the mark always moved
    still = said(range(8, 24), WORKED, met=MET)
    assert still == later(count("days", 16), shrove, at("chalk", "still_then_moved", range(8, 24), weekday="Saturday"))
    assert said(range(90, 106), met=MET) == later(count("days", 16))  # no feast, nothing stood still
    assert said(range(90, 105), met=MET, later=16) == later(count("days", 16))  # a skip of 15 days is 16 days later, and long


def test_a_feast_among_the_days() -> None:
    one = frag(PASSED.feasts["one"], feast="Lady Day")
    assert said(range(LADY_DAY, LADY_DAY + 1)) == later(count("day"), one)
    tuesday = said(range(CANDLEMAS_TUESDAY, CANDLEMAS_TUESDAY + 1))
    assert tuesday == later(count("day"), frag(PASSED.feasts["one"], feast="Candlemas"))
    assert said(range(LADY_DAY - 1, LADY_DAY + 1)) == later(count("days", 2), one)  # Tue and Wed
    assert sentence(frag(PASSED.feasts["many"], first="Candlemas", last="Lady Day")) in said(range(1, LADY_DAY + 1))
    assert frag(PASSED.feasts["two"], first="Lady Day", last="Easter Sunday") in said(range(LADY_DAY, 64))


def test_the_feasts_share_a_sentence_and_each_event_has_its_own() -> None:
    seven = said(range(LADY_DAY - 5, LADY_DAY + 2), met=("josiah",))  # Friday to Thursday, Cobb unmet
    assert seven == later(count("days", 7), frag(PASSED.feasts["one"], feast="Lady Day"),
                          at("carter", "two", range(LADY_DAY - 5, LADY_DAY + 2), first="Friday", last="Tuesday"), at("chalk", "moved", range(LADY_DAY - 5, LADY_DAY + 2), weekday="Saturday"))


def test_never_more_than_four_sentences() -> None:
    for start in range(2, 60, 4):
        for n in (1, 2, 3, 5, 7, 10, 14, 15, 20, 31, 60):
            for state in (START, WORKED):
                text = said(range(start, start + n), state, met=MET)
                # four is the most: chalk and the carter stand as their own sentences (design ruling, 2026-12-11), not a loosened check
                assert text.count(". ") <= 3, (start, n, text)


def test_once_an_ending_is_fixed_rings_due_among_the_days_hold_in_place_of_the_chalk() -> None:
    fixed = replace(WORKED, ending=Reached("nine_nights", "single", "plain"))
    shrove = frag(PASSED.feasts["one"], feast="Shrove Tuesday")
    one, two = (Hung("sedge_ferry", 15),), (Hung("sedge_ferry", 15), Hung("sedge_alms", 19), Hung("moss", None))
    held = said(range(8, 24), fixed, met=MET, wall=one)
    assert held == later(count("days", 16), [shrove, frag(PASSED.rings["one"])])
    assert said(range(8, 24), fixed, met=MET, wall=two).endswith(PASSED.listed([shrove, frag(PASSED.rings["many"])]) + ".")
    assert said(range(8, 24), WORKED, met=MET, wall=two).endswith(at("chalk", "still_then_moved", range(8, 24), weekday="Saturday") + ".")
    assert said(range(8, 24), fixed, met=MET, wall=(Hung("sedge_ferry", 40),)) == later(
        count("days", 16), shrove, at("chalk", "still_then_moved", range(8, 24), weekday="Saturday"))  # due after the days: the chalk stays


def test_without_its_opener_the_line_is_the_facts_alone_and_none_when_there_are_none() -> None:
    after = replace(START, day=range(22, 34).stop, met=("josiah",))
    days = [engine.day_facts(after, WORLD, d) for d in range(22, 34)]
    bare = days_passed_line(after, WORLD, days, 12, opener=False)
    assert bare is not None and bare.spans[0].text == " ".join([
        sentence(at("carter", "many", range(22, 34))), sentence(at("chalk", "moved", range(22, 34), weekday="Saturday"))])
    assert said(range(22, 34), met=("josiah",)).startswith(sentence(count("days", 12))), "the opener stays on the wait's line"
    quiet = replace(START, day=5)
    assert days_passed_line(quiet, WORLD, [engine.day_facts(quiet, WORLD, 4)], 2, opener=False) is None
