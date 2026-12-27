"""Saves of the shipped content played to a stated moment, then asked over HTTP.

Amos owes-by-serve on day 4 (camphor ointment, due day 12) and Ivy on day 5 (due day 13). The carter sells camphor on day 5,
paid with sleep tea or a herb. Under save seed 23 both come again on day 40 and both fall due on day 48."""
from collections.abc import Callable, Iterable
from typing import Any

from fastapi import FastAPI
from sqlalchemy import update

from gotobeds_app import engine
from gotobeds_app.db.tables import saves
from tests.api.seeded import seed, world_of
from tests.api.test_make_http import Save
from tests.guided import FIRST, unheld

Maker = Callable[[int], Any]
AMOS, IVY = "amos_hands_chilblains", "ivy_hands_chilblains"
OINTMENT = "camphor_ointment"
SHARED_SEED = 23
OWING = engine.Serve("", "chilblains", "comfrey")
WRONG = engine.Serve("", "festered", "yarrow")
HERBS = ("sage", "bog_myrtle")


def new(make_client: Maker, save_seed: int | None = None) -> Save:
    save = Save(make_client)
    if save_seed is not None:
        app = save.client.app
        assert isinstance(app, FastAPI)
        with app.state.database.engine.begin() as conn:
            conn.execute(update(saves).where(saves.c.id == save.id).values(seed=save_seed))
    return save


def _accepted(state: engine.State, world: engine.World, commands: Iterable[engine.Command]) -> engine.Command:
    for command in commands:
        try:
            engine.apply(state, command, world)
        except engine.Refused:
            continue
        return command
    raise AssertionError(f"nothing is accepted on day {state.day}, {state.slot.value}")


def _buying(state: engine.State) -> list[engine.Command]:
    buys: list[engine.Command] = [engine.Source("cart_camphor", p) for p in ("sleep_tea", *HERBS)]
    if not any(state.held(p) for p in ("sleep_tea", *HERBS)):
        buys += [engine.Make("sleep_tea"), engine.Source("herb_bed")]
    return buys


def advance(save: Save, day: int, slot: str = "morning", *, camphor: int = 0,
            answer: engine.Serve | None = OWING, first: engine.Serve = FIRST) -> engine.State:
    """Play to the first moment at or past (`day`, `slot`): serve Amos and Ivy with `answer` when they come (None lets
    them go), buy camphor up to `camphor` lumps, and let everyone else go."""
    world = world_of(save)
    order = ("morning", "afternoon", "night")

    def step(state: engine.State) -> engine.Command | None:
        if (state.day, order.index(state.slot.value)) >= (day, order.index(slot)):
            return None
        if engine.guided_open(state, world):
            return _accepted(state, world, [first, unheld(state, world, engine.EndSlot())])
        visit = engine.counter(state, world)
        commands: list[engine.Command] = []
        if answer is not None and visit in (AMOS, IVY):
            commands.append(engine.Serve(visit, answer.condition, answer.remedy))
        if state.held("camphor") < camphor:
            commands += _buying(state)
        return _accepted(state, world, [*commands, engine.Next(), engine.EndSlot()])

    return seed(save, step)


def clear_counter(save: Save) -> engine.State:
    """Let everyone at the counter go within this slot, so nothing but the ledger is left for End to take."""
    world = world_of(save)
    start: list[tuple[int, str]] = []

    def step(state: engine.State) -> engine.Command | None:
        start.append((state.day, state.slot.value))
        assert start[0] == start[-1], "letting the counter go left the slot"
        return None if engine.counter(state, world) is None else engine.Next()

    return seed(save, step)


def do(save: Save, *commands: engine.Command) -> None:
    for command in commands:
        kind, payload = engine.to_wire(command)
        sent = save.send(kind, payload)
        assert sent.status_code == 200, (kind, payload, sent.json())


def preview(save: Save) -> dict[str, Any]:
    got = save.client.get(f"/api/saves/{save.id}/end-slot-preview")
    assert got.status_code == 200, got.json()
    return got.json()


def due(view: dict[str, Any]) -> list[tuple[str, str]]:
    return [(e["visit"], e["how"]) for e in view["due_today"]]


def lapsed(state: dict[str, Any]) -> list[str]:
    return [n["visit"] for n in state["lapsed"]]


def held(state: dict[str, Any], thing: str) -> int:
    return next((s["count"] for s in state["stock"] if s["id"] == thing), 0)
