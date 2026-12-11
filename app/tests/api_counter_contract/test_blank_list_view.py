"""Ebba's list as the API lays it out (`api/views/blank_list.py`), on the shipped content: the first name on the first
line with its day, the sheet pinned from then on, and the shopkeeper's line last and blank."""
from gotobeds_app import engine
from gotobeds_app.api.views.blank_list import blank_list_view
from gotobeds_app.services import shipped
from gotobeds_app.minigames.diagnosis import check_case
from tests.guided import unheld

LIB = shipped()
WORLD = LIB.world()


def _until(state: engine.State, beat: str) -> engine.State:
    for _ in range(200):
        if engine.counter(state, WORLD) == beat:
            return state
        state = engine.apply(state, unheld(state, WORLD, engine.Next() if engine.counter(state, WORLD) else engine.EndSlot()), WORLD)
    raise AssertionError(f"{beat} never came")


def test_bryony_saying_she_called_the_wedding_off_writes_her_name_first_and_pins_the_sheet() -> None:
    state = _until(engine.replay(1, (), WORLD), "bryony_tom_cough")
    case = LIB.cases["bryony_tom_cough"]
    [win] = [w for w in check_case(case).winners if case.remedy(w.remedy).outcome == "bryony_told"]
    told = engine.apply(state, engine.Serve("bryony_tom_cough", win.condition, win.remedy), WORLD)
    assert blank_list_view(told, WORLD, False) is None, "being told to say no is not saying it"
    scene = _until(told, "bryony_called_it_off")
    assert scene.day == 54
    seen = engine.apply(scene, engine.Next(), WORLD)
    sheet = blank_list_view(seen, WORLD, False)
    assert sheet is not None and sheet.pinned
    first = sheet.lines[0]
    assert (first.name, first.yours) == ("Bryony Teale", False) and first.written is not None and first.written.day == 54
    assert [x.name for x in sheet.lines[1:]] == [None] * 4 and [x.yours for x in sheet.lines] == [False] * 4 + [True]
