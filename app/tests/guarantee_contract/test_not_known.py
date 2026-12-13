"""The shop takes no promise whose recipe it won't know before the due day (docs/decisions/counter.md, "A recipe is known
from a day or from a beat"): Abner's dropsy owes the angelica draught, known from day 184's morning, so with his visit
open on the ledger earlier than that the serve is refused `not_known_in_time` while the due day falls before 184, and
taken once a counter slot on or after it is left. A recipe the pool can owe is known once owed, so it is never refused so."""
from dataclasses import replace

from gotobeds_app.api.views.wall.ledger import ledger_entry
from gotobeds_app.engine import SLOT_HOURS, EndSlot, Refused, Serve, Slot, State, World, apply, new_game
from gotobeds_app.engine.supply.finish import finish_refusal
from tests.guarantee_contract.test_slot_finish import morning_on, shut_world
from tests.sim_contract.lib import library
from tests.visits_contract.build import to_counter

VISIT = "abner_maud_dropsy"
SERVE = Serve(VISIT, "maud_dropsy", "angelica_maud")
KNOWN = 184


def _open_on(day: int, due: int) -> tuple[State, World]:
    """Day `day`'s morning whole, the dropsy visit on the ledger due `due`, the book home."""
    w = library().world()
    start = replace(new_game(92, w), day=KNOWN, slot=Slot.MORNING, hours_left=SLOT_HOURS[Slot.MORNING], stock=(),
                    results=(("abner_maud_years", "maud_grey_hair"),))
    left = apply(to_counter(start, w, VISIT), EndSlot(), w)
    left = replace(left, day=day, slot=Slot.MORNING, hours_left=SLOT_HOURS[Slot.MORNING])
    return replace(left, ledger=tuple(replace(o, due=due) if o.visit == VISIT else o for o in left.ledger)), w


def _refusal(before: State, w: World) -> str | None:
    try:
        apply(before, SERVE, w)
    except Refused as raised:
        return raised.reason
    return None


def test_a_promise_due_before_its_recipe_is_known_is_refused_and_its_note_says_so():
    before, w = _open_on(KNOWN - 4, KNOWN - 1)
    assert _refusal(before, w) == "not_known_in_time"
    shown = ledger_entry(before, w, VISIT, KNOWN - 1)
    assert (shown.not_known_in_time, shown.no_counter_time, shown.book_away) == (True, False, None)


def test_a_promise_due_on_the_day_its_recipe_becomes_known_is_taken():
    before, w = _open_on(KNOWN - 4, KNOWN)
    assert _refusal(before, w) is None
    assert ledger_entry(before, w, VISIT, KNOWN).not_known_in_time is False


def test_not_known_in_time_wins_over_no_counter_time():
    """The herb bed's angelica comes only in an afternoon: with the afternoon shut, a same-day promise has no counter time
    on day 184 and on day 180 is not known in time as well."""
    for day, reason in ((KNOWN, "no_counter_time"), (KNOWN - 4, "not_known_in_time")):
        w = shut_world((day,))
        assert finish_refusal(morning_on(day, w), w, day, "angelica_draught") == reason


def test_a_recipe_the_pool_can_owe_is_never_refused_for_its_known_day():
    w = library().world()
    day_one = replace(new_game(19, w), stock=(("pearl_barley", 1),))
    assert finish_refusal(day_one, w, 2, "barley_water") is None
