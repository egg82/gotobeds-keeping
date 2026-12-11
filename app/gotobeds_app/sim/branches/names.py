"""Every name on Ebba's list can be written (`engine/standing/blank_list.py`): for each grimoire entry about a patron's
line whose `learned` is a `when` on one beat, and for each state it names, a run steered to play that beat into that
state (and up the chain of `when`s it waits on, as `check.py` does) plays on to the morning after the beat's night, and
the entry must be written by then (the steered player does owed work on the first night it can, and, as the branch
runs do, leaves a working that would walk it into the marsh), with every invariant held on the way. An entry whose `learned` is anything else is named in `NOT_CHECKED`. The shopkeeper's own line is not a
patron's: an ending's scene writes it and no run is steered to an ending, so its test reads it from a direct state
(`tests/ending_contract/test_all_right.py`)."""

from dataclasses import dataclass

from gotobeds_app.content import Library
from gotobeds_app.engine import YOURS, When, World

from ..run import Failure, Run
from ..violation import NOT_CHECKED, Violation
from .check import SEED, aims
from ..sweep.shard import mine, pick
from .pool import Steer, play_steered

NAME_WRITTEN = "name_written"
"""A name on Ebba's list that a run steered to its beat's state never wrote."""
NAMES_UNSTEERED = "name_written_unsteered"
"""Named in `NOT_CHECKED` for a name whose `learned` is not a `when` on one beat: no run is steered to it."""
SETTLE_DAYS = 2
"""Days past the beat's day the run plays to: a releasing owed is done that night and recorded the morning after."""


@dataclass(frozen=True)
class Named:
    entry: str
    state: str
    """The state of the entry's beat this run played toward."""
    run: Run
    written: bool

    @property
    def failures(self) -> tuple[Failure, ...]:
        if self.run.failures or self.written:
            return self.run.failures
        detail = f"{self.entry} was not written with its beat played to {self.state}"
        return (Failure(self.run.seed, self.run.player, Violation(NAME_WRITTEN, detail), self.run.log),)


def _day(world: World, beat: str) -> int | None:
    """The played day that places `beat`, or None."""
    return next((d.day for d in world.content.days.played for beats in d.beats.values() if beat in beats), None)


def check_names(library: Library, only: frozenset[str] | None = None, jobs: int = 1,
                checked: bool = True) -> tuple[Named, ...]:
    """One steered run per name entry and state its `learned` names, across `jobs` processes (`pool.py`); `only` limits
    it to those entries, and `checked` is `play`'s."""
    world = library.world()
    named: list[tuple[str, str]] = []
    steers: list[Steer] = []
    for e in world.content.grimoire.entries:
        if e.about[0] != "list" or e.about[1] == YOURS or (only is not None and e.id not in only):
            continue
        learned = e.learned
        day = _day(world, learned.beat) if isinstance(learned, When) and learned.beat and not learned.also else None
        if not isinstance(learned, When) or learned.beat is None or day is None:
            NOT_CHECKED[NAMES_UNSTEERED] = f"no steered run reaches {e.id}"
            continue
        for state in learned.states:
            named.append((e.id, state))
            steers.append((SEED, f"name:{e.id}:{state}", day + SETTLE_DAYS, aims(world, learned.beat, state)))
    keep = mine([(s[0], s[1]) for s in steers])
    runs = play_steered(library, pick(steers, keep), jobs, checked)
    return tuple(Named(id, state, run, any(x == id for x, _ in run.state.learned)) for (id, state), run in zip(pick(named, keep), runs))
