"""A derived walk's why on each step is its piece's reading once the walk is done, after "When it's done: " (`finished` in
each minigame), and a charm that acts on nothing never gets a step while a winner without one exists."""
from typing import Any

from gotobeds_app.minigames import bottle, forget, ring
from gotobeds_app.minigames.ring import unthread
from gotobeds_app.minigames.walk import CUT_WHY, DONE, FILLER_WHY, LAST_WHY
from gotobeds_app.services import shipped

LIB = shipped()


def test_a_bottle_step_says_what_its_layer_makes_once_done() -> None:
    call = LIB.callings["tom_door"]
    walk = bottle.walk(call.case, call.everyday)
    assert walk is not None
    assert [s.why for s in walk.steps] == [
        DONE + "Tom's own water: the bottle catches the ill luck aimed at Tom's new door and the ill luck aimed at next door, angry.",
        DONE + "A shaving off the new door: the bottle catches the ill luck aimed at Tom's new door, angry.",
        DONE + "Honey: the bottle catches the ill luck aimed at Tom's new door, gentle.", LAST_WHY]
    away = LIB.callings["wat_browband"]
    fen = bottle.walk(away.case, away.everyday)
    assert fen is not None and fen.steps[0].why.startswith(DONE + "Landing-stage water: the bottle calls ")


def test_every_bottle_step_has_a_finished_reading() -> None:
    for call in LIB.callings.values():
        walk = bottle.walk(call.case, call.everyday)
        assert walk is not None and all(s.why.startswith(DONE) for s in walk.steps[:-1]), call.case.id
        assert walk.steps[-1].why == LAST_WHY


def test_a_ring_step_says_what_its_charm_does_once_done() -> None:
    walk = ring.walk(LIB.threadings["hob_sprain"])
    assert walk is not None
    assert [s.why for s in walk.steps] == [
        DONE + "A thread from his dairy cloth names the sprain in Hob's wrist.",
        DONE + "Red wool holds the sprain in Hob's wrist.",
        DONE + "Comfrey root goes quiet, since a lead charm is beside it.",
        DONE + "Lead shot dulls the charms beside it.",
        DONE + "Goose feather goes quiet, since a lead charm is beside it.", LAST_WHY]


def _fillers(case: Any, plan: tuple[str, ...]) -> int:
    return len(plan) - len(ring.finished(case, plan))


def test_a_ring_walk_avoids_a_charm_that_acts_on_nothing_whenever_a_winner_does() -> None:
    chosen = 0
    for case in LIB.threadings.values():
        walk = ring.walk(case)
        assert walk is not None
        placed = tuple(s.act.charm for s in walk.steps[:-1] if isinstance(s.act, ring.Place))
        least = min(_fillers(case, r.charms) for r in ring.winners(case) if not r.side)
        assert _fillers(case, placed) == least, case.id
        assert sum(s.why == DONE + FILLER_WHY.format(case.charm(s.act.charm).name) for s in walk.steps[:-1]
                   if isinstance(s.act, ring.Place)) == least
        chosen += least == 0
    assert 0 < chosen < len(LIB.threadings), "some cases have a winner with no idle charm and some have none"


def test_a_forgetting_step_says_what_its_herb_does_once_lit() -> None:
    smoke = forget.walk(LIB.forgettings["bells_sickroom"])
    assert smoke is not None
    assert [s.why for s in smoke.steps] == [DONE + "Myrtle: it burns, and its smoke drives off the flies.", CUT_WHY, LAST_WHY]
    keeping = forget.walk(LIB.forgettings["wilf_agnes"])
    assert keeping is not None and keeping.steps[0].why == DONE + "Agnes: when it burns, this memory goes: Agnes coming up the causeway."
    assert keeping.steps[1].why == DONE + "Eel trap: wet, it keeps this memory: his eel trap by Abner's house."


def test_every_forgetting_step_has_a_finished_reading() -> None:
    for case in LIB.forgettings.values():
        walk = forget.walk(case)
        assert walk is not None
        assert all(s.why in (CUT_WHY, LAST_WHY) or s.why.startswith(DONE) for s in walk.steps), case.id


def test_an_unthreading_step_says_what_the_charm_frees_as_it_comes_off() -> None:
    walk = unthread.walk(LIB.unthreadings["maud_nights"].case)
    assert walk is not None
    assert [s.why for s in walk.steps] == [DONE + "Doorstep stone comes off, freeing her nights.", LAST_WHY]
    gate = unthread.walk(LIB.unthreadings["maud_years"].case)
    assert gate is not None and gate.steps[1].why == DONE + "Bedside taper comes off, and the cord closes up round the gap."
