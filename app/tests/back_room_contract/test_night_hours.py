"""Night work is never taken on its last open night without the hours to do it (docs/decisions/principles.md, "Every
shown number comes true"): `visits.owe` refuses `night_too_short` when the only night left before the work falls due is
tonight, fewer than a working's hours are left, and staying up can't make them up."""
from dataclasses import replace

import pytest

from gotobeds_app.engine import NIGHT_WORK_HOURS, NO_CONTENT, Open, Refused, Reply, Slot, State, Visit, World, calendar_from_data, owe
from tests.marsh_contract.build import calendar_data

THREAD = Visit("job", "pat", "diagnosis", (), "case", (), {"ring": Reply("real_problem", "l", works="r")}, False, 2,
               (), (), "draft")
RELEASE = replace(THREAD, on_outcome={"free": Reply("real_problem", "l", releases="u")})
COUNTER = replace(THREAD, on_outcome={"cured": Reply("real_problem", "l", hands_over="tea")})
WORLD = World(calendar_from_data(calendar_data()), NO_CONTENT)


def tonight(hours: int, due_in: int = 0, slept: tuple[int, ...] = ()) -> State:
    """The night of day 10, `hours` left, with `job` on the ledger falling due `due_in` days on."""
    return State(seed=0, day=10, slot=Slot.NIGHT, hours_left=hours, turn=0, ledger=(Open("job", 10 + due_in),),
                 slept=slept)


def _owe(state: State, visit: Visit) -> State:
    outcome = next(iter(visit.on_outcome))
    return owe(state, WORLD, visit, visit.on_outcome[outcome], outcome)


def test_a_releasing_due_tonight_with_too_few_hours_left_is_refused() -> None:
    with pytest.raises(Refused) as raised:
        _owe(tonight(2), RELEASE)
    assert raised.value.reason == "night_too_short", "a stay-up and a releasing both claim tomorrow's morning"


def test_a_threading_due_tonight_with_too_few_hours_left_is_refused_once_tomorrow_is_slept() -> None:
    with pytest.raises(Refused) as raised:
        _owe(tonight(2, slept=(11,)), THREAD)
    assert raised.value.reason == "night_too_short"


def test_a_threading_a_stay_up_can_make_room_for_is_taken() -> None:
    assert _owe(tonight(2), THREAD).ledger[-1].works == "r"


def test_the_hours_or_a_later_night_let_it_be_taken() -> None:
    assert _owe(tonight(NIGHT_WORK_HOURS), RELEASE).ledger[-1].releases == "u"
    assert _owe(tonight(2, due_in=1), RELEASE).ledger[-1].releases == "u", "tomorrow's night is whole"
    assert _owe(replace(tonight(2), slot=Slot.AFTERNOON), RELEASE).ledger[-1].releases == "u", "tonight is still whole"


def test_counter_work_is_never_held_to_the_night() -> None:
    assert _owe(tonight(0, due_in=1), COUNTER).ledger[-1].owes == "tea", "tomorrow's counter is still to come"
    assert _owe(replace(tonight(0), stock=(("tea", 1),)), COUNTER).ledger[-1].owes == "tea", "one is on the shelf"
    with pytest.raises(Refused) as raised:
        _owe(tonight(0), COUNTER)
    assert raised.value.reason == "no_counter_time", "due tonight with none held: no counter time is left (#795)"
