"""Maud's dropsy can never stand `open` or `owed` on day 275, nor Amos's bell `owed` on day 261, so the echoes keyed on
them there name neither (#1096, #1095). A commission leaves the ledger on the first day entered after its due day unless
a remedy is set aside for it (`engine/counter/visits.py`, "Deadlines"); one set aside is called back for in the next
front-room slot the shopkeeper is awake in, and going by hands it over (`counter/aside.py`, `slots.returning`). The
dropsy, placed on day 184, is due on day 187; the bell, placed on day 215, on day 219, and a calling back owes no counter
remedy, so nothing can be set aside for it. Each control plants the change that would let the state stand and sees it."""
from dataclasses import replace

import pytest

from gotobeds_app.engine import (
    Choose, EndSlot, Next, Refused, Serve, SetAside, Slot, State, World, apply, counter, new_game, standing,
)
from tests.sim_contract.lib import library

DROPSY, DROPSY_DAY, ECHO_DAY = "abner_maud_dropsy", 184, 275
BELL, BELL_DAY, BURIAL_DAY = "amos_bell", 215, 261


def _at_counter(world: World, day: int, slot: Slot, visit: str, *results: tuple[str, str]) -> State:
    state = replace(new_game(1, world), day=day, slot=slot, results=results)
    while counter(state, world) != visit:
        state = apply(state, Next(), world)
    return state


def _on(world: World, state: State, day: int) -> State:
    while state.day < day:
        state = apply(state, EndSlot(), world)
    return state


def _dropsy(world: World) -> State:
    return _at_counter(world, DROPSY_DAY, Slot.MORNING, DROPSY, ("abner_maud_years", "maud_grey_hair"))


def _angelica_owed(world: World) -> State:
    case = library().cases[world.content.visit_by_id[DROPSY].case or ""]
    serve = next(Serve(DROPSY, c, r) for c, rs in case.treats.items() for r in rs if case.remedy(r).outcome == "abner_angelica")
    owed = apply(_dropsy(world), serve, world)
    assert standing(owed, DROPSY) == "owed"
    return owed


def _set_aside(world: World) -> State:
    owed = _angelica_owed(world)
    return apply(replace(owed, stock=(*owed.stock, ("angelica_draught", 1))), SetAside(DROPSY), world)


def _with_visit(world: World, visit: str, **changes: object) -> World:
    visits = tuple(replace(v, **changes) if v.id == visit else v for v in world.content.visits)
    return replace(world, content=replace(world.content, visits=visits))


def _bell_owed(world: World) -> State:
    at = _at_counter(world, BELL_DAY, Slot.AFTERNOON, BELL, ("wat_teaches_calling", "browband_called"))
    owed = apply(at, Choose(BELL, world.content.visit_by_id[BELL].picks[0].outcome), world)
    assert standing(owed, BELL) == "owed"
    return owed


def test_the_dropsy_gone_by_is_open_only_to_its_due_day() -> None:
    world = library().world()
    opened = apply(_dropsy(world), Next(), world)
    assert [(o.visit, o.due) for o in opened.ledger] == [(DROPSY, DROPSY_DAY + 3)]
    assert standing(_on(world, opened, ECHO_DAY), DROPSY) == "none"


def test_control_a_later_due_day_would_leave_the_dropsy_open_on_day_275() -> None:
    world = _with_visit(library().world(), DROPSY, due_in_days=ECHO_DAY)
    assert standing(_on(world, apply(_dropsy(world), Next(), world), ECHO_DAY), DROPSY) == "open"


def test_the_angelica_owed_lapses_and_set_aside_is_called_back_for() -> None:
    world = library().world()
    assert standing(_on(world, _angelica_owed(world), ECHO_DAY), DROPSY) == "none"
    assert standing(_on(world, _set_aside(world), ECHO_DAY), DROPSY) == "abner_angelica"


def test_control_with_no_call_back_the_angelica_set_aside_stays_owed_on_day_275() -> None:
    world = _with_visit(library().world(), DROPSY, returns=None)
    assert standing(_on(world, _set_aside(world), ECHO_DAY), DROPSY) == "owed"


def test_the_bell_owed_lapses_and_nothing_can_be_set_aside_for_it() -> None:
    world = library().world()
    owed = _bell_owed(world)
    with pytest.raises(Refused, match="^not_owed$"):
        apply(owed, SetAside(BELL), world)
    assert standing(_on(world, owed, BURIAL_DAY), BELL) == "none"


def test_control_a_later_due_day_would_leave_the_bell_owed_on_day_261() -> None:
    world = _with_visit(library().world(), BELL, due_in_days=BURIAL_DAY)
    assert standing(_on(world, _bell_owed(world), BURIAL_DAY), BELL) == "owed"
