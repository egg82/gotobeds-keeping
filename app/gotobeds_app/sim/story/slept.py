"""Slept-through mornings that fall on a day nobody plays: a readout, never a failure.

A stay-up or a night releasing is paid for with the next morning (`State.slept`). When that day has no played-day entry
in the content, nothing at the counter is missed and the night costs only the sleep tally."""

from dataclasses import dataclass, field

from gotobeds_app.engine import State, World


@dataclass(frozen=True)
class Slept:
    night: int
    day: int
    """The morning slept through."""


@dataclass
class SleptMornings:
    total: int = 0
    unplayed: list[Slept] = field(default_factory=list[Slept])

    def record(self, before: State, after: State, world: World) -> None:
        """Count each morning `after` has slept through that `before` had not, against the day the command was given on."""
        for day in after.slept[len(before.slept):]:
            self.total += 1
            if day not in world.content.played_by_day:
                self.unplayed.append(Slept(before.day, day))
