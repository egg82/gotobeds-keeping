"""A promise whose fork fails only because the county took the recipe book on a reading chalked after the acceptance is
forgiven and counted (`sim/guarantee/exempt.py`; docs/decisions/principles.md, "Every shown number comes true"). The
keepings below chalk a visit from day 195 that has the book away from 200 to 214 (the one from 179 to 193 came first);
the counter is shut on days 195 to 199, so the only days left to make the work are the ones with the book away."""
from dataclasses import replace

from gotobeds_app.engine import SLOT_HOURS, EndSlot, Serve, Slot, State, World, apply, new_game
from gotobeds_app.engine.marsh.assessor import book_absences
from gotobeds_app.sim.guarantee import accepted
from tests.calendar_contract.build import cal, event
from tests.sim_contract.lib import library
from tests.visits_contract.build import to_counter

VISIT = "abner_maud_dropsy"
SERVE = Serve(VISIT, "maud_dropsy", "angelica_maud")
KEPT = tuple((d, "keeping") for d in (164, 172, 178, 181, 185, 195))
LIB = library()


def _world(shut: range) -> World:
    w = LIB.world()
    when = {"dates": [w.calendar.date_of(d).isoformat() for d in shut]}
    shutting = cal(events=[event("shut", when, closes=["morning", "afternoon"])]).events
    return replace(w, calendar=replace(w.calendar, events=(*w.calendar.events, *shutting)))


def _taken(day: int, due: int, shut: range = range(195, 200), kept: tuple[tuple[int, str], ...] = KEPT) -> tuple[State, State, World]:
    """The visit taken on `day`'s afternoon with no hours left, due `due`, the keepings `kept` chalked."""
    w = _world(shut)
    start = replace(new_game(92, w), day=184, slot=Slot.MORNING, hours_left=SLOT_HOURS[Slot.MORNING], stock=(),
                    results=(("abner_maud_years", "maud_grey_hair"),))
    left = apply(to_counter(start, w, VISIT), EndSlot(), w)
    left = replace(left, day=187, slot=Slot.AFTERNOON, hours_left=SLOT_HOURS[Slot.AFTERNOON])
    after = apply(left, SERVE, w)
    now = {"day": day, "slot": Slot.AFTERNOON, "hours_left": 0, "workings": kept}
    after = replace(after, ledger=tuple(replace(o, due=due) if o.visit == VISIT else o for o in after.ledger), **now)
    return replace(left, **now), after, w


def test_the_work_a_later_absence_leaves_no_day_for_is_forgiven_and_counted() -> None:
    before, after, w = _taken(194, 201)
    assert book_absences(after, w) == ((179, 193),)
    checked = accepted(before, after, LIB, w)
    assert (checked.violations, checked.exempt) == ([], 1)


def test_an_absence_known_at_the_acceptance_is_not_forgiven() -> None:
    before, after, w = _taken(196, 201)
    assert book_absences(after, w) == ((179, 193), (200, 214))
    checked = accepted(before, after, LIB, w)
    assert (len(checked.violations), checked.exempt) == (1, 0)


def test_another_refusal_in_the_way_is_not_forgiven() -> None:
    before, after, w = _taken(194, 201, range(195, 202))
    checked = accepted(before, after, LIB, w)
    assert (len(checked.violations), checked.exempt) == (1, 0)


def test_an_absence_that_misses_the_window_is_not_forgiven() -> None:
    """The book is away from 186 to 200, known when the work is taken on day 190 for day 199; the reading of the next days
    sends it away again from 200, the day after the work falls due."""
    before, after, w = _taken(190, 199, range(300, 301), tuple((d, "keeping") for d in (151, 152, 167, 169, 180, 188)))
    assert book_absences(after, w) == ((186, 200),)
    checked = accepted(before, after, LIB, w)
    assert (len(checked.violations), checked.exempt) == (1, 0)
