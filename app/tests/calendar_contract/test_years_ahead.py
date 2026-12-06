"""A shown date says how many game years it lies ahead (a game year is a calendar year): 0 in today's year, 1 from the
first of January on, and the words that follow a date in a later year are the same on every line the server writes."""
from dataclasses import replace
from datetime import date

from gotobeds_app import engine
from gotobeds_app.api.day_views import day_at
from gotobeds_app.api.views.exits import fills
from gotobeds_app.engine.content.date_text import day_text, later_year
from gotobeds_app.services import shipped

WORLD = shipped().world()
FIRST = WORLD.calendar.first_day


def number(on: date) -> int:
    return (on - FIRST).days + 1


def at(day: int) -> engine.State:
    return engine.State(seed=1, day=day, slot=engine.Slot.MORNING, hours_left=1, turn=0)


def ahead(today: date, shown: date) -> int:
    return engine.years_ahead(at(number(today)), WORLD, number(shown))


def test_today_and_a_later_day_of_the_same_year_are_not_ahead() -> None:
    assert ahead(date(FIRST.year, 12, 30), date(FIRST.year, 12, 30)) == 0
    assert ahead(FIRST, date(FIRST.year, 12, 31)) == 0


def test_the_first_of_january_is_next_year_and_the_same_date_a_year_on_is_too() -> None:
    assert ahead(date(FIRST.year, 12, 31), date(FIRST.year + 1, 1, 1)) == 1
    assert ahead(date(FIRST.year, 2, 23), date(FIRST.year + 1, 2, 23)) == 1
    assert ahead(FIRST, date(FIRST.year + 2, 1, 1)) == 2


def test_a_past_day_is_never_ahead() -> None:
    assert ahead(date(FIRST.year + 1, 1, 2), date(FIRST.year, 12, 31)) == 0


def test_the_view_and_the_servers_words_carry_it() -> None:
    state = at(number(date(FIRST.year, 2, 23)))
    day = number(date(FIRST.year + 1, 2, 23))
    assert day_at(state, WORLD, day).years_ahead == 1
    facts = engine.day_facts(state, WORLD, day)
    assert day_text(facts, 1) == "Tuesday 23 February next year"
    assert day_text(facts, 0) == "Tuesday 23 February"
    assert (later_year(0), later_year(1), later_year(2)) == ("", " next year", " in 2 years")


def test_an_exit_names_a_commission_due_next_year_so() -> None:
    visit = WORLD.content.visit_by_id["lettice_son_walks"]
    due = number(date(FIRST.year + 1, 2, 23))
    state = replace(at(number(date(FIRST.year, 2, 23))), ledger=(engine.Open(visit.id, due),))
    assert fills(state, WORLD, visit)["due"] == "Tuesday 23 February next year"
