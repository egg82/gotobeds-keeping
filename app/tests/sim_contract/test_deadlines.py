"""A deadline leaves the player a slot to act in: the simulator's check and the content loader's both go red when every
slot the action needs is closed in the window, and stay quiet when an earlier night is open or the shipped content is
played, and the call-back check follows a call-back a slept morning moves."""
from dataclasses import replace

from gotobeds_app.content.deadline_checks import acting_slots, check_deadlines
from gotobeds_app.engine import Content, Hung, Open, SLACK_DAYS, Slot, State, new_game
from gotobeds_app.sim.collected import Collected
from gotobeds_app.sim.deadlines import check_deadlines as check_state
from tests.sim_contract.lib import library

SHIPPED = library().calendar
ORDINARY = replace(SHIPPED, events=tuple(replace(e, closes_in_ending=None, closes_after=None) for e in SHIPPED.events))
"""The shipped calendar with the nine nights closed in every year and every ending, the way an ordinary closure is: a
fixture to plant a closed slot in, since the shipped calendar closes nights only in an ending, and deadline checks leave
that out."""
WORLD = replace(library().world(), calendar=ORDINARY)
CLOSED = next(d for d in range(1, 800) if ORDINARY.is_closed(d, Slot.NIGHT))
"""The first closed night of the fixture calendar; the closing runs on from it."""
RING_VISIT = "wat_kit_renewal"
RING = WORLD.content.rings[0]
_ALONE = tuple(v if v.id == RING_VISIT else replace(v, due_in_days=None) for v in library().content.visits)
BASE = replace(library().content, rings=library().content.rings[:1], visits=_ALONE)
"""The shipped content with only the first ring and only the ring's commission dated, so a planted closed night reads as
one problem (a played visit due inside the fixture's closed nights would read as a second)."""
BEFORE = new_game(1, WORLD)


def _taken(day: int, due: int):
    """The state a commission owing a ring is first on the ledger in, taken on the morning of `day`."""
    return check_state(BEFORE, replace(BEFORE, day=day, slot=Slot.MORNING, ledger=(Open(RING_VISIT, due),)), WORLD)


def _hung(due: int):
    return check_state(BEFORE, replace(BEFORE, wall=(Hung(RING.id, due, RING.holders),)), WORLD)


def _moved(content: Content, day: int, due_in_days: int) -> Content:
    played = tuple(replace(d, day=day) if any(RING_VISIT in b for b in d.beats.values()) else d for d in content.days.played)
    visits = tuple(replace(v, due_in_days=due_in_days) if v.id == RING_VISIT else v for v in content.visits)
    return replace(content, days=replace(content.days, played=played), visits=visits)


def _ring_dated(content: Content, day: int) -> Content:
    on = WORLD.calendar.date_of(day)
    return replace(content, rings=(replace(RING, due=(on.month, on.day)), *content.rings[1:]))


def test_a_commission_with_every_night_closed_goes_red_and_an_earlier_open_night_keeps_it_quiet():
    assert [v.invariant for v in _taken(CLOSED + 1, CLOSED + 3)] == ["deadline_closed"]
    assert _taken(CLOSED - 2, CLOSED + 3) == []  # the due night is closed, the night of day CLOSED - 2 is not
    content = BASE
    [problem] = check_deadlines(_moved(content, CLOSED + 1, 3), ORDINARY)
    assert (problem.reason, problem.where) == ("visit_due_closed", f"visits[{[v.id for v in content.visits].index(RING_VISIT)}].due_in_days")
    assert check_deadlines(_moved(content, CLOSED - 2, 5), ORDINARY) == ()


def test_a_ring_with_every_slack_night_closed_goes_red_and_an_earlier_open_night_keeps_it_quiet():
    assert [v.invariant for v in _hung(CLOSED)] == ["deadline_closed"]
    assert _hung(CLOSED - SLACK_DAYS + 1) == _hung(CLOSED - 1) == []  # the slack window's last night is closed, an earlier one is open
    content = BASE
    assert [(p.where, p.reason) for p in check_deadlines(_ring_dated(content, CLOSED), ORDINARY)] == [("rings[0].due", "ring_no_open_night")]
    assert check_deadlines(_ring_dated(content, CLOSED - SLACK_DAYS + 1), ORDINARY) == ()


CALLER = "josiah_fog_cough"


def _setup() -> tuple[State, State, State, Collected]:
    """Set aside on day 32 afternoon with day 33's morning awake, then the night makes it slept through."""
    w = library().world()
    base = new_game(1, w)
    returns = w.content.visit_by_id[CALLER].returns
    aside = replace(base, day=32, slot=Slot.AFTERNOON, ledger=(Open(CALLER, 40, owes="x", set_aside=True),))
    slept = replace(aside, slot=Slot.NIGHT, slept=(33,))
    woken = replace(slept, day=33, slot=Slot.AFTERNOON, next_up=(returns,))
    return aside, slept, woken, Collected()


def test_the_return_not_brought_in_the_awake_slot_still_goes_red() -> None:
    w = library().world()
    aside, slept, woken, collected = _setup()
    collected.record(replace(aside, ledger=()), aside, w)
    collected.record(aside, slept, w)
    missed = replace(woken, next_up=())
    assert collected.record(slept, missed, w) == []
    found = collected.record(missed, replace(missed, slot=Slot.NIGHT), w)
    assert [v.invariant for v in found] == ["not_collected"]


def test_a_remedy_made_from_the_herb_bed_needs_an_afternoon_before_its_due_day():
    visits = {v.id: v for v in WORLD.content.visits}
    assert acting_slots(visits["abner_maud_dropsy"], WORLD.content) == (Slot.AFTERNOON,)
    assert acting_slots(visits[RING_VISIT], WORLD.content) == (Slot.NIGHT,)
    day = 100

    def taken(slot: Slot):
        return check_state(BEFORE, replace(BEFORE, day=day, slot=slot, ledger=(Open("abner_maud_dropsy", day),)), WORLD)
    assert [v.invariant for v in taken(Slot.NIGHT)] == ["deadline_closed"]  # its last afternoon has gone by
    assert taken(Slot.AFTERNOON) == []
