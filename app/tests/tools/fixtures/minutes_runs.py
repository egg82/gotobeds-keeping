"""The runs `minutes_gaps.json` is captured from and `test_play_minutes.py` replays. A run that has to reach a state
steers to it (`sim/branches/steer.py`), so a change that reshuffles the player's own draws cannot move it."""
from gotobeds_app.content import Library
from gotobeds_app.sim.branches.steer import Aim, pinned, setting_aside, stocking
from gotobeds_app.sim.players import PLAYERS
from gotobeds_app.sim.run import Run, play

RUNS: tuple[tuple[int, str, tuple[Aim, ...]], ...] = (
    (1, "obliging", ()),
    (2, "random", (("bryony_keep_gran", "terms:closed"), ("abner_years_again", "declined"))),
)
"""(seed, player, aims). The obliging run plays every night working, a trade and waits; the random one is steered into
closing a terms asking, declining a visit and setting aside the remedy a commission owes. Both make a recipe not yet
made before ending a day slot (`stocking`), so a run holds an owed remedy to set aside whatever its own draws."""


def play_run(library: Library, seed: int, player: str, day: int) -> Run:
    """The run of RUNS for `seed` and `player`, to `day`, unchecked."""
    aims = next(a for s, p, a in RUNS if (s, p) == (seed, player))
    return play(library, seed, player, day, using=setting_aside(stocking(pinned(PLAYERS[player], aims))), checked=False)
