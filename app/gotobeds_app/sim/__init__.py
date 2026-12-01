"""The simulator (docs/systems.md, "Simulator"; docs/engineering.md, "Simulator"): seeded players play the real content
through the engine and it fails only on invariants. Rhythm and pacing are printed, never thresholds.

- `play(library, seed, player, target_day) -> Run`: `player` is `"random"` (picks among the commands the state allows,
  refused ones too), `"diligent"` (threads an owed ring that holds when the night allows, hands over what is owed when
  it can, makes an owed remedy it lacks, and serves every commission with a winning answer) or `"obliging"` (the same,
  but serves what was asked for where a remedy meets the request). A `Run` holds the command log, the
  final state, the `Readout` and its `Failure`s, each with the seed, player and log that reproduce it.
- `check_cases(library)`: every case solves with no shortcut (content checks and the solver, reused), diagnosis and
  ring threading alike; a threading's guided First plays through one allowed action at a time.
- Invariants checked while playing: a wait's and an end of slot's preview comes true; an accepted make spends the
  hours its listed recipe showed and leaves a kept input's stock as it was; a threading is accepted only when the night's
  work listed it open, and spends the hours and years it showed; every calendar date shown holds; every certain supply
  day shown holds the same arrivals and visitors when it comes, and work accepted at the counter has every input
  offered before its due day;
  the engine's waitable listing matches what it accepts; a chapter skip runs only from an arc's end with nothing open,
  lands on the next played day and is the one the end-slot preview showed; no softlock, the target day is reached; the
  log replays to the state. `NOT_CHECKED` names what cannot be checked yet and why.
- `python -m gotobeds_app.sim [--seeds N] [--days D]`: plays seeds 1..N, every player, to day D (default: the day after
  the last played day), prints logfmt readouts and exits 1 on a violation.

Imports the engine, the content loader and the minigame solvers through their public entry points; nothing imports it.
"""

from .cases import check_cases
from .readout import MINUTES_DIAGNOSIS, MINUTES_LEFT, MINUTES_SCENE, MINUTES_TRADE, Readout
from .run import Failure, Run, play
from .violation import NOT_CHECKED, Violation

__all__ = ["MINUTES_DIAGNOSIS", "MINUTES_LEFT", "MINUTES_SCENE", "MINUTES_TRADE", "NOT_CHECKED", "Failure", "Readout", "Run",
           "Violation", "check_cases", "play"]
