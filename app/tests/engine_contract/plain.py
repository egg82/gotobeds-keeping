"""A calendar with nothing on it (no feast, event or moon), and `new_game`/`apply`/`replay` bound to it, for the tests
whose subject is not the calendar."""
from collections.abc import Iterable

from gotobeds_app import engine

CAL = engine.calendar_from_data({"first_day": "2026-02-02", "feasts": [], "events": [], "moon": {"source": "none", "phases": []}})
WORLD = engine.World(CAL)


def new_game(seed: int) -> engine.State:
    return engine.new_game(seed, WORLD)


def apply(state: engine.State, command: engine.Command) -> engine.State:
    return engine.apply(state, command, WORLD)


def replay(seed: int, commands: Iterable[engine.Command]) -> engine.State:
    return engine.replay(seed, commands, WORLD)
