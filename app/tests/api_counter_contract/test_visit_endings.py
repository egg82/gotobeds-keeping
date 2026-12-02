"""Bryony's first visit ends with her going, on the promised path and at the hand-over, and the tea comes back on day
four as her having slept (docs/decisions.md, "Every visit ends with the visitor going")."""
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
    assert [s["id"] for s in handed["said"]] == ["bryony_takes_sleep_tea", "bryony_goes"]
    assert handed["state"]["counter"] is None and handed["state"]["ledger"] == []


def test_after_the_tea_her_next_visit_opens_on_her_having_slept(make_client: Maker):
    state = _seeded(make_client, "bryony_slept").state()
    assert (state["day"], state["counter"]["beat"]) == (4, "bryony_slept")
    assert [line["id"] for line in state["counter"]["lines"]] == ["bryony_slept"]
