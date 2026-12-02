"""The simulator (docs/systems.md, "Simulator"; docs/engineering.md, "Simulator"): seeded players play the real content
through the engine and it fails only on invariants. Rhythm and pacing are printed, never thresholds.

- `play(library, seed, player, target_day) -> Run`: `player` is `"random"` (picks among the commands the state allows,
  refused ones too), `"diligent"` (threads an owed ring that holds when the night allows, hands over what is owed when
  it can, makes an owed remedy it lacks, sourcing an input it cannot make it from, and serves every commission with a winning answer) or `"obliging"` (the same,
  but serves what was asked for where a remedy meets the request). A `Run` holds the command log, the
  final state, the `Readout` and its `Failure`s, each with the seed, player and log that reproduce it.
- `check_cases(library)`: every case solves with no shortcut (content checks and the solver, reused), diagnosis and
  ring threading alike; a threading's guided First plays through one allowed action at a time.
- Invariants checked while playing: a wait's and an end of slot's preview comes true; an accepted make spends the
  hours its listed recipe showed and leaves a kept input's stock as it was; a threading is accepted only when the night's
  work listed it open, and spends the hours and years it showed; a sourcing is accepted exactly when `offers` listed it
  with no refusal, and spends the hours, takes the remedy and brings the stock it showed; every calendar date shown holds; every certain supply
  day shown holds the same arrivals and visitors when it comes, and work accepted at the counter has every input
  offered before its due day;
  the engine's waitable listing matches what it accepts; a chapter skip runs only from an arc's end with nothing open,
  lands on the next played day and is the one the end-slot preview showed; no softlock, the target day is reached; the
  log replays to the state; no new commission or hung or renewed ring is left with no open slot its work needs
  (`deadlines.py`). `NOT_CHECKED` names what cannot be checked yet and why.
- `check_branches(library)` (`branches/`): every visit or scene with a `when` comes to the counter in a run steered to
  each state its `when` names, and every scene with a `when` on trust comes in a run steered to each band it names (the
  patron's earlier visits served for the most trust, left owed to lapse, or let go), with every invariant above checked
  on the way; a `Branch` per run, its `failures` empty when it came.
- `check_names(library)` (`branches/names.py`): every name on Ebba's list is written in a run steered to each state of
  the beat its `learned` names; a `Named` per run.
- `check_assessor(library)` and `check_ending_scenes(library)` (`scenes/`): Cobb's stage scenes and Wat's warning, in the
  sweep, and every scene that waits on an ending, in `--endings`, each come in a steered run or are held with an issue.
- `python -m gotobeds_app.sim --reach [--seeds N]` (`policies/`): plays each named player policy, each variant of it, with
  seeds 1..N to the morning after the ending day and prints how often it reaches each ending, beside the target of the one
  it aims at; the same invariants are checked on the way.
- `python -m gotobeds_app.sim [--seeds N] [--days D]`: plays seeds 1..N, every player, to day D (default: the day after
  the last played day), then every branch and name and the Assessor's scenes, prints logfmt readouts and exits 1 on a violation.

Imports the engine, the content loader and the minigame solvers through their public entry points; nothing imports it.
"""

from .branches import Branch, check_branches
from .content.cases import check_cases
from .readout import MINUTES, Readout, beat_kind
from .run import Failure, Run, play
from .violation import NOT_CHECKED, Violation

__all__ = ["Branch", "check_branches", "MINUTES", "beat_kind", "NOT_CHECKED", "Failure", "Readout", "Run",
           "Violation", "check_cases", "play"]
