"""A commission taken while the county has the recipe book (docs/decisions/marsh.md, "The Assessor reads the chalk"): the shop takes Abner's dropsy remedy only when its cheapest finish can happen by the due
day on a day the book is home, unless the recipe is known by heart. The keepings below put the book away from day 179 to
193, back on 193 (`book_back`); the due day is moved on the ledger entry to put the last book-home day at, and after, it."""
from dataclasses import replace

import pytest

from gotobeds_app.api.views.wall.ledger import ledger_entry
from gotobeds_app.engine import SLOT_HOURS, EndSlot, Refused, Serve, Slot, State, World, apply, book_back, new_game
from gotobeds_app.engine.supply.finish import finish_refusal
from tests.sim_contract.lib import library
from tests.visits_contract.build import to_counter

VISIT = "abner_maud_dropsy"
SERVE = Serve(VISIT, "maud_dropsy", "angelica_maud")
KEPT = tuple((d, "keeping") for d in range(160, 187))
REMEDY = "angelica_draught"
BACK = 193


def _taken_with_the_book_away(due: int) -> tuple[State, World]:
    """Day 187's afternoon whole, the visit on the ledger due `due`, the book away until day 193."""
    w = library().world()
    start = replace(new_game(92, w), day=184, slot=Slot.MORNING, hours_left=SLOT_HOURS[Slot.MORNING], stock=(),
                    results=(("abner_maud_years", "maud_grey_hair"),))
    left = apply(to_counter(start, w, VISIT), EndSlot(), w)
    left = replace(left, day=187, slot=Slot.AFTERNOON, hours_left=SLOT_HOURS[Slot.AFTERNOON], workings=KEPT)
    left = replace(left, ledger=tuple(replace(o, due=due) if o.visit == VISIT else o for o in left.ledger))
    assert book_back(left, w, 187) == BACK
    return left, w


def _refusal(before: State, w: World) -> str | None:
    try:
        apply(before, SERVE, w)
    except Refused as raised:
        return raised.reason
    return None


def _by_heart(before: State, w: World) -> State:
    recipe = next(r for r in w.content.recipes if r.makes == REMEDY)
    return replace(before, made=((recipe.id, len(recipe.hours)),))


def test_the_book_away_to_the_due_day_and_not_known_by_heart_is_refused_book_away() -> None:
    before, w = _taken_with_the_book_away(BACK - 1)
    assert _refusal(before, w) == "book_away"
    shown = ledger_entry(before, w, VISIT, BACK - 1)
    assert (shown.no_counter_time, shown.book_away is not None and shown.book_away.day) == (False, BACK)


def test_a_recipe_known_by_heart_is_taken_while_the_book_is_away() -> None:
    before, w = _taken_with_the_book_away(BACK - 1)
    assert _refusal(_by_heart(before, w), w) is None


def test_the_book_back_on_the_last_day_the_finish_fits_is_taken() -> None:
    before, w = _taken_with_the_book_away(BACK)
    assert _refusal(before, w) is None
    assert ledger_entry(before, w, VISIT, BACK).book_away is None


def test_the_book_back_the_day_after_it_falls_due_is_refused() -> None:
    before, w = _taken_with_the_book_away(BACK - 1)
    assert finish_refusal(before, w, BACK - 1, REMEDY) == "book_away"
    assert finish_refusal(before, w, BACK, REMEDY) is None


@pytest.mark.parametrize("hours", [3, 0])
def test_a_book_home_day_that_lacks_the_hours_stays_no_counter_time(hours: int) -> None:
    before, w = _taken_with_the_book_away(BACK)
    short = replace(before, ledger=tuple(replace(o, due=BACK) for o in before.ledger), day=BACK, hours_left=hours)
    assert finish_refusal(short, w, BACK, REMEDY) == "no_counter_time"


def _promised(before: State) -> State:
    """The visit taken: it owes the remedy, the shop holds none."""
    return replace(before, ledger=tuple(replace(o, owes=REMEDY, outcome="abner_angelica") if o.visit == VISIT else o for o in before.ledger))


def test_a_promise_the_book_now_bars_says_so_on_its_wall_note() -> None:
    before, w = _taken_with_the_book_away(BACK - 1)
    shown = ledger_entry(_promised(before), w, VISIT, BACK - 1)
    assert (shown.owes is not None, shown.no_counter_time, shown.book_away is not None and shown.book_away.day) == (True, False, BACK)


def test_a_promise_the_book_is_home_in_time_for_or_known_by_heart_says_nothing() -> None:
    before, w = _taken_with_the_book_away(BACK)
    assert ledger_entry(_promised(before), w, VISIT, BACK).book_away is None
    away, w = _taken_with_the_book_away(BACK - 1)
    assert ledger_entry(_by_heart(_promised(away), w), w, VISIT, BACK - 1).book_away is None


def test_a_promise_short_of_hours_on_the_day_the_book_is_home_stays_quiet() -> None:
    before, w = _taken_with_the_book_away(BACK)
    short = replace(_promised(before), day=BACK, hours_left=0)
    shown = ledger_entry(short, w, VISIT, BACK)
    assert (shown.no_counter_time, shown.book_away) == (False, None)


def test_a_promise_already_made_and_set_aside_has_nothing_the_book_bars() -> None:
    before, w = _taken_with_the_book_away(BACK - 1)
    aside = replace(_promised(before), ledger=tuple(replace(o, set_aside=True) for o in _promised(before).ledger))
    assert ledger_entry(aside, w, VISIT, BACK - 1).book_away is None
