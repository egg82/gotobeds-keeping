"""What was said in the slot a command ended is marked so in the place (`SaidView.in_ended_slot`), over the real API: the
page reads it in the room the visitor leaves (docs/decisions/counter.md, "Every visit ends with the visitor going")."""
from dataclasses import replace
from datetime import date
from typing import Any

import pytest
from fastapi import FastAPI
from sqlalchemy import update

from gotobeds_app import engine
from gotobeds_app.api.views.exits import exit_of
from gotobeds_app.db.engine import Database
from gotobeds_app.db.tables import saves
from gotobeds_app.services import shipped
from gotobeds_app.sim.branches.steer import steered
from gotobeds_app.sim.run import play
from tests.api.place.test_place_http import place, put
from tests.api.seeded import seed, world_of
from tests.api.test_make_http import Maker, Save

LIB = shipped()


def dealt(make_client: Maker, number: int) -> Save:
    """A new save dealt from seed `number`."""
    save = Save(make_client)
    app = save.client.app
    assert isinstance(app, FastAPI)
    database: Database = app.state.database
    with database.engine.begin() as conn:
        conn.execute(update(saves).where(saves.c.id == save.id).values(seed=number))
    return save


def at_beat(make_client: Maker, beat: str) -> Save:
    """A save of seed 7 with each beat let go and each slot ended until `beat` is at the counter."""
    save = dealt(make_client, 7)
    world = world_of(save)

    def step(state: engine.State) -> engine.Command | None:
        here = engine.counter(state, world)
        return None if here == beat else engine.EndSlot() if here is None else engine.Next()
    seed(save, step)
    return save


def moved(save: Save, kind: str, payload: dict[str, object] | None = None) -> dict[str, Any]:
    sent = save.send(kind, payload)
    assert sent.status_code == 200
    return sent.json()


def marks(kept: dict[str, Any]) -> list[tuple[str, bool]]:
    return [(s["line"]["id"], s["in_ended_slot"]) for s in kept["said"]]


def test_ivy_left_on_friday_is_seen_out_before_tuesday(make_client: Maker):
    save = at_beat(make_client, "ivy_bottle")
    assert (save.state()["day"], save.state()["slot"]) == (215, "afternoon")
    got = moved(save, "end_slot")
    assert (got["state"]["day"], got["state"]["slot"]) == (219, "morning")
    first, *landed = got["place"]["said"]
    assert (first["line"]["id"], first["in_ended_slot"]) == ("ivy_bottle_goes_left", True)
    assert (first["line"]["light"], first["people"][0]["id"]) == (None, "ivy"), "her own room's light, and her face"
    assert landed and not any(s["in_ended_slot"] for s in landed), "the days that passed are said where play lands"
    assert all(s["people"] == [] for s in landed if s["line"]["speaker"]["kind"] == "shop"), "she has gone from the shop"


@pytest.mark.parametrize(("beat", "named"), [("wilf_eel_dare", ""), ("echo_sedge_girl_gone", "Mr Cobb")])
def test_the_days_that_passed_are_the_shops_to_say_and_draw_nobody(make_client: Maker, beat: str, named: str):
    """A scene let go with no exit leaves nothing marked: whoever was there has still gone by the time the line is said."""
    said = moved(at_beat(make_client, beat), "end_slot")["place"]["said"]
    line = said[0]["line"]
    assert line["speaker"]["kind"] == "shop" and named in "".join(s["text"] for s in line["spans"])
    assert "passed" in line["spans"][0]["text"]
    assert [s["people"] for s in said] == [[]] * len(said)


def test_hob_left_in_the_afternoon_is_seen_out_before_the_night(make_client: Maker):
    got = moved(at_beat(make_client, "hob_bottle"), "end_slot")
    assert (got["state"]["day"], got["state"]["slot"]) == (30, "night")
    assert marks(got["place"]) == [("hob_bottle_goes_left", True)]


def test_a_wait_sees_the_visitor_out_before_it_passes_the_days(make_client: Maker):
    got = moved(at_beat(make_client, "ivy_stomach_bad"), "wait_for", {"target": "cobb"})
    (line, ended), *landed = marks(got["place"])
    assert (line, ended) == ("ivy_customer_goes_left", True)
    assert landed and not any(ended for _, ended in landed)


def test_a_name_written_as_a_beat_is_let_go_is_said_in_the_slot_it_was_written(make_client: Maker):
    save = dealt(make_client, 1)
    world = world_of(save)
    log = iter(play(LIB, 1, "random", 55, checked=False).log)
    state = seed(save, lambda s: None if engine.counter(s, world) == "bryony_called_it_off" else next(log))
    assert state.slot == engine.Slot.MORNING
    assert marks(moved(save, "end_slot")["place"]) == [("list_written_2", True)]


def test_a_name_written_before_the_saturday_waited_for_says_the_mark_will_move(make_client: Maker):
    """Lettice's name is written on a Friday morning as the player waits for Saturday's chalk: said on the Friday, so the
    Saturday it moves is still to come."""
    save = dealt(make_client, 3)
    world = world_of(save)
    log = iter(play(LIB, 3, "random", 34, checked=False).log)
    state = seed(save, lambda s: None if engine.counter(s, world) == "lettice_coat_burns_late" else next(log))
    assert (state.day, state.slot) == (33, engine.Slot.MORNING)
    got = moved(save, "wait_for", {"target": "chalk"})
    assert got["state"]["day"] == 34
    first = got["place"]["said"][0]
    assert (first["line"]["id"], first["in_ended_slot"]) == ("list_written_1", True)
    assert first["line"]["spans"][-1]["text"].endswith("will move on Saturday after all.")


def test_a_slot_ended_with_nobody_there_marks_nothing(make_client: Maker):
    save = dealt(make_client, 7)
    world = world_of(save)
    seed(save, lambda s: engine.Next() if engine.counter(s, world) is not None else None)
    assert save.state()["counter"] is None
    waited = moved(save, "wait_for", {"target": "carter"})["place"]
    assert waited["said"] and not any(ended for _, ended in marks(waited)), "the days passed are said on landing"
    while save.state()["counter"] is not None:
        moved(save, "next")
    got = moved(save, "end_slot")
    assert not any(ended for _, ended in marks(got["place"]))


def test_a_visit_whose_reply_shows_them_go_marks_nothing(make_client: Maker):
    """The reply is said at the counter it was given at: no slot ended. Once they have gone, ending the slot says no exit."""
    save = dealt(make_client, 1)
    world = world_of(save)
    goes = {(v.id, r) for v in world.content.visits for r, reply in v.on_outcome.items() if reply.goes}
    aimed = steered((("lettice_offers_cups", "cups_kept"),), walks=False)
    log = iter(play(LIB, 1, "diligent", 230, checked=False, using=aimed).log)
    last: engine.Command = engine.Next()

    def step(state: engine.State) -> engine.Command | None:
        nonlocal last
        last = next(log)
        after = engine.apply(state, last, world)
        new = after.results[len(state.results):]
        return None if any(r in goes for r in new) else last
    seed(save, step)
    kind, payload = engine.to_wire(last)
    replied = marks(moved(save, kind, dict(payload))["place"])
    assert replied and not any(ended for _, ended in replied)
    while save.state()["counter"] is not None:
        moved(save, "next")
    assert not any(ended for _, ended in marks(moved(save, "end_slot")["place"]))


def test_the_exit_is_kept_with_its_mark_until_the_reading_passes_it(make_client: Maker):
    """What a reload reads: the exit first, at the line the slip stands at, and never again once it has been read."""
    save = at_beat(make_client, "ivy_bottle")
    left = moved(save, "end_slot")["place"]
    assert place(save) == left and left["index"] == 0
    assert put(save, left["after"], 1, pages=left["pages"]) == 204
    assert place(save) == {**left, "index": 1}


def test_an_exits_date_is_worded_from_the_day_it_is_said(make_client: Maker) -> None:
    """Work promised in December for January is due "next year", though the slot the visitor leaves ends the year."""
    world = world_of(dealt(make_client, 1))
    first = world.calendar.date_of(1)
    day = (date(first.year, 12, 31) - first).days + 1
    visit = next(v for v in world.content.visits if v.id == "bryony_keep_gran")
    owed = (engine.Open(visit.id, day + 5, works="gran_keeping"),)
    before = engine.State(seed=1, day=day, slot=engine.Slot.NIGHT, hours_left=6, turn=0, ledger=owed, next_up=(visit.id,))
    assert engine.counter(before, world) == visit.id
    said = exit_of(before, replace(before, day=day + 1, slot=engine.Slot.MORNING, next_up=()), engine.EndSlot(), world)
    assert said is not None and said[0] == "bryony_keep_gran_goes_promised"
    assert said[1]["due"].endswith("January next year")
