"""Bryony's first visit ends with her going, on the promised path and at the hand-over, and the tea comes back on day
four as her having slept (docs/decisions.md, "Every visit ends with the visitor going")."""
import pytest
from fastapi import FastAPI

from gotobeds_app import engine
from tests.api.seeded import seed
from tests.api.test_make_http import Save

from .play import CASE, Maker

BACK = "bryony_back_for_tea"


def _to_tea(world: engine.World, stop: str):
    """A step that serves the sleep tea, makes it when it can, hands it over once she is back for it and lets every
    other beat or slot go, stopping once `stop` is at the counter."""
    def step(state: engine.State) -> engine.Command | None:
        here = engine.counter(state, world)
        if here == stop:
            return None
        if here == CASE:
            return engine.Serve(CASE, "bryony_sleepless", "sleep_tea")
        if state.held("sleep_tea") == 0 and any(r.id == "sleep_tea" for r in engine.makeable(state, world)):
            return engine.Make("sleep_tea")
        if here == BACK and engine.owed(state, CASE) is not None:
            return engine.HandOver(CASE)
        return engine.Next() if here is not None else engine.EndSlot()
    return step


def _seeded(make_client: Maker, stop: str) -> Save:
    save = Save(make_client)
    app = save.client.app
    assert isinstance(app, FastAPI)
    seed(save, _to_tea(app.state.services.world, stop))
    return save


def test_handing_the_tea_over_on_the_step_shows_her_go_and_ends_her_waiting(make_client: Maker):
    save = _seeded(make_client, BACK)
    assert save.state()["counter"]["beat"] == BACK
    handed = save.send("hand_over", {"visit": CASE}).json()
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
