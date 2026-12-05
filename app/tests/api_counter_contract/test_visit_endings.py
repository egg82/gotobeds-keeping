"""Bryony's first visit ends with her going, on the promised path and as she calls back for the tea, and the tea comes
back on day four as her having slept (docs/decisions/counter.md, "Every visit ends with the visitor going")."""
from typing import Any

import pytest
from fastapi import FastAPI

from gotobeds_app import engine
from gotobeds_app.engine.content.book import MONTHS
from tests.api.seeded import seed
from tests.api.test_make_http import Save

from .play import CASE, Maker

BACK = "bryony_back_for_tea"


def _to_tea(world: engine.World, stop: str):
    """A step that serves the sleep tea, makes it for her when it can and lets every other beat or slot go (her return
    for it among them), stopping once `stop` is at the counter."""
    def step(state: engine.State) -> engine.Command | None:
        here = engine.counter(state, world)
        if here == stop:
            return None
        if here == CASE:
            return engine.Serve(CASE, "bryony_sleepless", "sleep_tea")
        owed = engine.owed(state, CASE)
        if owed is not None and not owed.set_aside and any(r.id == "sleep_tea" for r in engine.makeable(state, world)):
            return engine.Make("sleep_tea", CASE)
        return engine.Next() if here is not None else engine.EndSlot()
    return step


def _seeded(make_client: Maker, stop: str) -> Save:
    save = Save(make_client)
    app = save.client.app
    assert isinstance(app, FastAPI)
    seed(save, _to_tea(app.state.services.world, stop))
    return save


def test_her_return_for_the_tea_shows_her_take_it_and_go_and_ends_her_waiting(make_client: Maker):
    save = _seeded(make_client, BACK)
    assert save.state()["counter"]["beat"] == BACK
    handed = save.send("next").json()
    assert [s["id"] for s in handed["said"]] == ["bryony_takes_sleep_tea", "bryony_goes_served"]
    assert handed["state"]["counter"] is None and handed["state"]["ledger"] == []


def test_after_the_tea_her_next_visit_opens_on_her_having_slept(make_client: Maker):
    state = _seeded(make_client, "bryony_slept").state()
    assert (state["day"], state["counter"]["beat"]) == (4, "bryony_slept")
    assert [line["id"] for line in state["counter"]["lines"]] == ["bryony_slept"]


def test_turning_her_down_shows_her_go_with_nothing_for_gran(make_client: Maker):
    declined = Save(make_client).send("decline", {"visit": CASE}).json()
    assert [s["id"] for s in declined["said"]] == ["bryony_goes_declined"]


def _at_wilf(make_client: Maker) -> Save:
    save = Save(make_client)
    for kind in ("next", "end_slot", "end_slot"):
        save.send(kind)
    assert save.state()["counter"]["beat"] == "wilf_eels"
    return save


def test_wilf_let_go_takes_his_eels_home_and_the_door_bangs(make_client: Maker):
    gone = _at_wilf(make_client).send("next").json()
    [exit_line] = gone["said"]
    assert exit_line["id"] == "wilf_goes_unsalved" and [s["cue"] for s in exit_line["spans"] if s["cue"]] == ["door"]
    assert gone["state"]["counter"] is None


@pytest.mark.parametrize(("kind", "payload"), [("next", {}), ("wait_for", {"target": "carter"})])
def test_wilf_goes_after_the_salt_jar_however_it_is_left(make_client: Maker, kind: str, payload: dict[str, str]):
    save = _at_wilf(make_client)
    assert save.send("trade", {"visit": "wilf_eels"}).json()["state"]["counter"]["beat"] == "salt_jar_empty"
    gone = save.send(kind, payload).json()
    assert [s["id"] for s in gone["said"]][:1] == ["wilf_leaves_pail"]


def _to_wat(world: engine.World):
    def step(state: engine.State) -> engine.Command | None:
        here = engine.counter(state, world)
        if here == "wat_kit_renewal":
            return None
        return engine.Next() if here is not None else engine.EndSlot()
    return step


def _at_wat(make_client: Maker) -> Save:
    save = Save(make_client)
    app = save.client.app
    assert isinstance(app, FastAPI)
    seed(save, _to_wat(app.state.services.world))
    return save


def _wat(save: Save) -> engine.Visit:
    app = save.client.app
    assert isinstance(app, FastAPI)
    return app.state.services.world.content.visit_by_id["wat_kit_renewal"]


def test_wat_let_go_says_his_own_last_word_and_the_door_shuts(make_client: Maker):
    save = _at_wat(make_client)
    [exit_line] = save.send("next").json()["said"]
    assert exit_line["id"] == _wat(save).leaves["left"] and exit_line["speaker"]["kind"] == "shop"
    assert [s["cue"] for s in exit_line["spans"] if s["cue"]] == ["door"]


def test_wat_promised_his_keeping_leaves_it_with_you_by_its_due_day(make_client: Maker):
    save = _at_wat(make_client)
    asked = save.send("serve", {"visit": "wat_kit_renewal", "condition": "keeping_slack", "remedy": "renew"}).json()
    own = _wat(save).leaves["promised"]
    assert asked["said"][-1]["id"] != own and asked["state"]["counter"]["beat"] == "wat_kit_renewal"
    (owed,) = [o for o in asked["state"]["ledger"] if o["visit"] == "wat_kit_renewal"]
    taken = save.send("terms", {"visit": "wat_kit_renewal", "term": "wat_nothing"}).json()
    exit_text = "".join(s["text"] for s in taken["said"][-1]["spans"])
    due: dict[str, Any] = owed["due"]
    month = MONTHS[int(due["month"]) - 1]
    assert taken["said"][-1]["id"] == own
    assert "Wat" in exit_text and f"{due['weekday'].capitalize()} {due['day_of_month']} {month}" in exit_text
