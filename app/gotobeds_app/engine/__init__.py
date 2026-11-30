"""The engine (docs/systems.md, "The engine"): pure Python, stdlib only, no clock and no I/O. A save's seed and its
command log give its state, so any save replays exactly (docs/decisions.md, "The game is deterministic; chance decides
flavour only" and "Time is spent, never raced").

The contract, re-exported here; callers import from `gotobeds_app.engine`, never from its modules:

- `new_game(seed) -> State`: day 1, the morning slot, its full hours.
- `apply(state, command) -> State`: the state after one command, its `turn` one higher, or `Refused` with a reason
  code (`bad_hours`, `not_enough_hours`, checked in that order); a refused command leaves nothing changed (states are
  immutable values). Spending a slot's last hour does not end it: only `EndSlot` moves to the next slot.
- `Refused` is an exception with a `reason` attribute holding the code; `apply`, `replay` and `from_wire` raise it.
- `replay(seed, commands) -> State`: `new_game` then `apply` of each, in order; `Refused` if any is refused.
- `to_wire(command) -> (kind, payload)` and `from_wire(kind, payload) -> Command`: the stored form (a kind string and a
  JSON-shaped dict), so a save's log holds no engine types. `from_wire` raises `Refused("unknown_command")` or
  `Refused("bad_payload")`; `from_wire(*to_wire(c)) == c` for every command, including ones `apply` would refuse
  (a `Wait(0)` survives the wire and is refused by `apply` as `bad_hours`).
- `date_of(day) -> date`: the calendar date of a game day; no date ends the game.
- `draw(state, stream, items) -> (item, State)`: the next item from a seeded shuffle bag (`chance.py`).
"""

from .chance import draw
from .commands import Command, EndSlot, Wait, from_wire, to_wire
from .day import FIRST_DAY, SLOT_HOURS, Slot, date_of
from .play import Refused, apply, new_game, replay
from .state import State

__all__ = [
    "FIRST_DAY", "SLOT_HOURS", "Command", "EndSlot", "Refused", "Slot", "State", "Wait", "apply", "date_of", "draw", "from_wire", "new_game",
    "replay", "to_wire",
]
