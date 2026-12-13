"""Wat's fair-day re-ask when Kit's release was promised and lapsed (#1085): he opens with the day he was promised, not
with a request for something that lets Kit grow, and the day-107 echo reads what was done with the re-ask, whether it was
let go, left, or turned down. Each test starts from a planted state on the fair's morning."""
from dataclasses import replace

from gotobeds_app.api.counter_views import counter_view
from gotobeds_app.engine import Choose, Decline, Next, SLOT_HOURS, Slot, State, apply, counter

from tests.content.test_wat_later_visits import FAIR, GROW, GROW_AGAIN, RELEASE_LAPSED, WORLD, beats_at_counter, morning

OPENING = ("wat_comes_from_fair", "wat_fair_boots", "wat_no_such_thing", "wat_fair_lapsed")


def _at_the_re_ask(lapsed: bool) -> State:
    state = morning(FAIR, results=((GROW, "none"),), diagnosed=RELEASE_LAPSED if lapsed else ())
    while counter(state, WORLD) != GROW_AGAIN:
        state = apply(state, Next(), WORLD)
    return state


def _opening(lapsed: bool) -> list[str]:
    state = _at_the_re_ask(lapsed)
    view = counter_view(state, WORLD)
    assert view is not None
    return [x.id for x in view.lines if x.id in OPENING]


def _day_107(state: State) -> list[str]:
    return beats_at_counter(replace(state, day=107, slot=Slot.MORNING, hours_left=SLOT_HOURS[Slot.MORNING], turn=0, beat=0))


def test_he_opens_with_the_promised_day_when_the_release_lapsed_and_asks_for_something_to_let_kit_grow_otherwise() -> None:
    assert _opening(lapsed=True) == ["wat_comes_from_fair", "wat_fair_lapsed"]
    assert _opening(lapsed=False) == ["wat_comes_from_fair", "wat_fair_boots", "wat_no_such_thing"]


def test_the_lapsed_opening_still_leads_into_the_release_choice() -> None:
    state = apply(_at_the_re_ask(lapsed=True), Choose(GROW_AGAIN, GROW_AGAIN), WORLD)
    assert [o.releases for o in state.ledger] == ["kit_whole"]


def test_the_day_107_echo_reads_the_re_ask_let_go_or_turned_down_and_never_answered() -> None:
    let_go = apply(_at_the_re_ask(lapsed=True), Next(), WORLD)
    turned_down = apply(_at_the_re_ask(lapsed=True), Decline(GROW_AGAIN), WORLD)
    never_seen = morning(FAIR, results=((GROW, "none"),), diagnosed=RELEASE_LAPSED)
    assert dict(let_go.results)[GROW_AGAIN] == "left" and dict(turned_down.results)[GROW_AGAIN] == "declined"
    assert GROW_AGAIN not in dict(never_seen.results)
    assert "echo_kit_release_lapsed" in _day_107(let_go) and "echo_kit_release_declined" not in _day_107(let_go)
    assert "echo_kit_release_lapsed" in _day_107(never_seen) and "echo_kit_release_declined" not in _day_107(never_seen)
    assert "echo_kit_release_declined" in _day_107(turned_down) and "echo_kit_release_lapsed" not in _day_107(turned_down)


def test_a_release_that_was_not_promised_has_neither_echo() -> None:
    let_go = apply(_at_the_re_ask(lapsed=False), Next(), WORLD)
    assert not {"echo_kit_release_lapsed", "echo_kit_release_declined"} & set(_day_107(let_go))
