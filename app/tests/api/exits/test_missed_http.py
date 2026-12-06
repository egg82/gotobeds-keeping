"""A wrong serve of an ordinary customer leaves with the regular's `missed` exit, a right one with the served exit
(docs/decisions/counter.md, "The front room's ordinary customers"). The reply's `meets` field picks it, over the real
API."""
from itertools import count
from typing import Any

import pytest
from fastapi import FastAPI
from sqlalchemy import update

from gotobeds_app import engine
from gotobeds_app.db.engine import Database
from gotobeds_app.db.tables import saves
from gotobeds_app.minigames.diagnosis import Answer, winners
from gotobeds_app.services import shipped
from tests.api.seeded import seed, world_of
from tests.api.test_make_http import Maker, Save

LIB = shipped()
FIRST = (engine.Serve("bryony_gran_tired", "bryony_sleepless", "sleep_tea"), engine.Make("sleep_tea", "bryony_gran_tired"),
         engine.Next())
"""Day one's guided First done, so the morning's customer is at the counter."""


def asking_wrong(world: engine.World) -> int:
    """A seed whose day-one customer asks for the wrong remedy, so a reply meets only the request: about a third of the
    pool asks for the right one, and a save's own seed is random."""
    def customer(seed: int) -> engine.Visit:
        state = engine.new_game(seed, world)
        for command in FIRST:
            state = engine.apply(state, command, world)
        return world.content.visit_by_id[engine.counter(state, world) or ""]
    return next(s for s in count(1) if any(r.meets == "request" for r in customer(s).on_outcome.values()))


def at_customer(make_client: Maker) -> tuple[Save, engine.Visit]:
    save = Save(make_client)
    world = world_of(save)
    app = save.client.app
    assert isinstance(app, FastAPI)
    database: Database = app.state.database
    with database.engine.begin() as conn:
        conn.execute(update(saves).where(saves.c.id == save.id).values(seed=asking_wrong(world)))
    queue = list(FIRST)
    state = seed(save, lambda s: queue.pop(0) if queue else None)
    return save, world.content.visit_by_id[engine.counter(state, world) or ""]


def answer_meeting(visit: engine.Visit, meets: str) -> Answer:
    case = LIB.cases[visit.case or ""]
    return next(Answer(c, r) for c, rs in case.treats.items() for r in rs
                if visit.on_outcome[case.remedy(r).outcome].meets == meets and (meets == "real_problem") == (Answer(c, r) in winners(case)))


def serve(save: Save, visit: engine.Visit, answer: Answer) -> dict[str, Any]:
    sent = save.send("serve", {"visit": visit.id, "condition": answer.condition, "remedy": answer.remedy})
    assert sent.status_code == 200
    return sent.json()


def test_serving_the_asked_remedy_plays_the_missed_exit(make_client: Maker) -> None:
    save, visit = at_customer(make_client)
    body = serve(save, visit, answer_meeting(visit, "request"))
    assert body["meets"] == "request" and body["said"][-1]["id"] == visit.leaves["missed"] != visit.leaves["served"]


def test_serving_a_remedy_the_customer_neither_asked_for_nor_needed_plays_the_missed_exit_too(make_client: Maker) -> None:
    save, visit = at_customer(make_client)
    body = serve(save, visit, answer_meeting(visit, "neither"))
    assert body["meets"] == "neither" and body["said"][-1]["id"] == visit.leaves["missed"]


def test_the_right_serve_plays_the_served_exit(make_client: Maker) -> None:
    save, visit = at_customer(make_client)
    body = serve(save, visit, answer_meeting(visit, "real_problem"))
    assert body["meets"] == "real_problem" and body["said"][-1]["id"] == visit.leaves["served"]


@pytest.mark.parametrize("meets", ["request", "neither", "real_problem"])
def test_a_serve_costs_the_same_hours_and_trust_whichever_exit_plays(make_client: Maker, meets: str) -> None:
    save, visit = at_customer(make_client)
    before = save.state()
    after = serve(save, visit, answer_meeting(visit, meets))["state"]
    assert (after["hours_left"], after["trust"], after["stock"], after["ledger"]) == (
        before["hours_left"] - 1, before["trust"], before["stock"], before["ledger"])
