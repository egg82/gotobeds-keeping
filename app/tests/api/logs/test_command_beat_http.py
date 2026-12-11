"""A command's `save.command` line names the beat it advanced, from the engine's one classifier, and carries ids and kinds
only. Each Next below is sent over HTTP from a state a steered run reached (`tests/tools/fixtures/minutes_runs.py`)."""
import logging
from collections.abc import Callable

import psycopg
import pytest
from fastapi.testclient import TestClient

from gotobeds_app import engine
from gotobeds_app.services import shipped
from gotobeds_app.sim.main import target_day
from tests.api.seeded import seed, world_of
from tests.api.test_make_http import Save
from tests.tools.fixtures.minutes_runs import play_run

Maker = Callable[[int], TestClient]


def _first_next(world: engine.World, seed_: int, player: str, beat: str) -> tuple[list[engine.Command], engine.Command, engine.State, engine.State]:
    """The run's commands before its first Next of `beat`, that Next, and the states either side of it."""
    log = play_run(shipped(), seed_, player, target_day(shipped())).log
    state = engine.new_game(seed_, world)
    for i, command in enumerate(log):
        after = engine.apply(state, command, world)
        if isinstance(command, engine.Next) and engine.beat_kind(command, state, after) == beat:
            return list(log[:i]), command, state, after
        state = after
    raise AssertionError(f"the run never plays a Next that is a {beat}")


@pytest.mark.parametrize(("seed_", "player", "beat"), [(1, "obliging", "scene"), (1, "obliging", "let_go"),
                                                       (2, "random", "closes_terms")])
def test_a_next_logs_the_beat_it_advanced_and_the_readout_prices_the_same_one(
        make_client: Maker, db_url: str, caplog: pytest.LogCaptureFixture, seed_: int, player: str, beat: str):
    save = Save(make_client)
    before, command, state, after = _first_next(world_of(save), seed_, player, beat)
    with psycopg.connect(db_url, autocommit=True) as conn:  # the run's seed, so its commands apply to this save
        conn.execute("UPDATE saves SET seed = %s WHERE id = %s", (seed_, save.id))
    queue = iter(before)
    seed(save, lambda _: next(queue, None))
    caplog.set_level(logging.INFO, logger="gotobeds.saves")
    assert save.send("next").status_code == 200
    line = [dict(getattr(r, "fields")) for r in caplog.records if r.msg == "save.command"][-1]
    assert line["beat"] == beat == engine.beat_kind(command, state, after)
    assert set(line) == {"save", "position", "kind", "beat", "seconds_since"}
    assert all(isinstance(v, int | float | str | None) for v in line.values()) and line["kind"] == "next"


def test_a_serve_logs_its_own_beat(make_client: Maker, caplog: pytest.LogCaptureFixture):
    save = Save(make_client)
    save.past_first()
    caplog.set_level(logging.INFO, logger="gotobeds.saves")
    assert save.send("wait", {"hours": 1}).status_code == 200
    line = [dict(getattr(r, "fields")) for r in caplog.records if r.msg == "save.command"][-1]
    assert line["beat"] == "wait" and line["kind"] == "wait"
