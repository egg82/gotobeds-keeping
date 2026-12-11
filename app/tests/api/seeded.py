"""A save brought to a later state in one write. The engine chooses and checks each command in process, and the whole run
is appended to the stored log at once. A test reaches a far day this way without one request, and so one whole-log
replay, per command (`api/play_routes.py`); everything it then asserts still goes through the routes."""
from collections.abc import Callable

from fastapi import FastAPI
from sqlalchemy import select

from gotobeds_app import engine
from gotobeds_app.db.engine import Database
from gotobeds_app.db.tables import saves
from gotobeds_app.services import Services
from gotobeds_app.saves.interface import Command
from tests.api.test_make_http import Save
from tests.guided import unheld

Step = Callable[[engine.State], engine.Command | None]
"""The next command to play from a state, or None to stop there."""


def world_of(save: Save) -> engine.World:
    """The world the save's app plays against. A step reading the engine through this one shares the engine's own kept
    readings; a second `World` built from the same content makes each side evict the other's, and the walk works
    every reading out again at each command."""
    app = save.client.app
    assert isinstance(app, FastAPI)
    services: Services = app.state.services
    return services.world


def seed(save: Save, step: Step) -> engine.State:
    """Play `step`'s commands from the save's current state and append them to its log together; the state they reach.
    A command the rules refuse raises `engine.Refused` before anything is written."""
    app = save.client.app
    assert isinstance(app, FastAPI)
    svc: Services = app.state.services
    database: Database = app.state.database
    with database.engine.connect() as conn:
        account = conn.execute(select(saves.c.account_id).where(saves.c.id == save.id)).scalar_one()
    stored = svc.saves.load(account, save.id, whole=True)
    state = engine.replay(stored.seed, [engine.from_wire(c.kind, dict(c.payload)) for c in stored.tail], svc.world)
    played: list[Command] = []
    while (command := step(state)) is not None:
        command = unheld(state, svc.world, command)
        state = engine.apply(state, command, svc.world)
        played.append(Command(*engine.to_wire(command)))
    if played:
        svc.saves.append(account, save.id, stored.info.commands, played)
        save.log += len(played)
    return state
