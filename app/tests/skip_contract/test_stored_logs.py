"""Logs stored before the chapter skip existed replay unrefused to the same state. `stored_logs.json` was captured from
the simulator's runs on the engine before the skip (commit 4bde6cb): each log ends day 7's night, the shipped arc's
end, under the old rules, and plays on past it. They are replayed against week one alone, the content they were played
against: a played day added later stops a stored wait that passes it, which is the content's change, not the skip's."""
import json
from pathlib import Path

from gotobeds_app.engine import EndSlot, Slot, apply, from_wire, new_game, replay

from tests.sim_contract.lib import week_one_world

LOGS = json.loads((Path(__file__).parent / "stored_logs.json").read_text())


def test_every_stored_log_replays_unrefused_to_the_state_it_reached() -> None:
    world = week_one_world()
    assert len(LOGS) == 3
    for stored in LOGS:
        state = replay(stored["seed"], [from_wire(k, p) for k, p in stored["commands"]], world)
        final = stored["final"]
        assert (state.day, state.slot.value, state.hours_left, state.turn) == (
            final["day"], final["slot"], final["hours_left"], final["turn"])
        assert [[o.visit, o.due, o.owes, o.outcome] for o in state.ledger] == final["ledger"]
        assert [list(r) for r in state.results] == final["results"]
        assert [list(s) for s in state.stock] == final["stock"]


def test_the_stored_logs_end_the_arc_night_and_play_on_past_it() -> None:
    world = week_one_world()
    assert next(d for d in world.content.days.played if d.day == 7).ends_arc
    crossed = 0
    for stored in LOGS:
        state = new_game(stored["seed"], world)
        for kind, payload in stored["commands"]:
            command = from_wire(kind, payload)
            if (state.day, state.slot, command) == (7, Slot.NIGHT, EndSlot()):
                crossed += 1
            state = apply(state, command, world)
        assert state.day > 7
    assert crossed >= 1
