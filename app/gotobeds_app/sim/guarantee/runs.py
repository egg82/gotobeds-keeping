"""The imperfect players' runs (`players/imperfect.py`), seeds 1..N each, played to the day after the last played day
with the acceptance fork on (`python -m gotobeds_app.sim --imperfect`): the policies' runs fork in `policies/runs.py`, the
seeded players' in the sweep."""

from gotobeds_app.content import Library

from ..branches.pool import Forked
from ..players.imperfect import IMPERFECT
from ..run import Run, play


def _played(library: Library, job: tuple[str, int, int]) -> Run:
    name, seed, target = job
    return play(library, seed, name, target, using=IMPERFECT[name], forks=True)


def imperfect_runs(library: Library, seeds: int, target: int, jobs: int = 1) -> list[Run]:
    """Each imperfect player's run of each seed, in player then seed order."""
    with Forked(library, jobs) as pool:
        return pool.map(_played, [(name, seed, target) for name in IMPERFECT for seed in range(1, seeds + 1)])
