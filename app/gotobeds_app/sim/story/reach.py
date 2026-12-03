"""How often one policy's runs reach each ending, beside the share its row aims at (`reach` on the ending row the policy
aims at, and `light_reach` for the light version of any ending, held against the careful policy; `policies/`,
docs/decisions.md, "Every way and ending has two routes"). A readout for tuning content, never a failure: when the two
disagree, the deadlines, recovery visits and trust sources move, never the route floor."""

from collections import Counter
from dataclasses import dataclass, field

from gotobeds_app.engine import World

from ..run import Run

LIGHT = "light"


@dataclass
class Reach:
    runs: int = 0
    endings: Counter[str] = field(default_factory=Counter[str])
    light: int = 0
    minutes: list[float] = field(default_factory=list[float])
    """Each run's estimated minutes (`readout.py`), for the hours readout."""
    customer_minutes: list[float] = field(default_factory=list[float])
    """Of those, each run's minutes on the front room's ordinary customers."""

    def add(self, run: Run) -> None:
        self.runs += 1
        self.minutes.append(run.readout.minutes)
        self.customer_minutes.append(run.readout.customer_minutes)
        reached = run.state.ending
        if reached is not None:
            self.endings[reached.id] += 1
            self.light += reached.colouring == LIGHT

    def rows(self, world: World, aim: str | None, light: bool) -> list[tuple[str, float | None, float]]:
        """(ending id, target percent or None, measured percent) per ending row, then `"light"` for the light version. Only
        the row `aim` carries its target, and the light version its own when `light`."""
        endings = world.content.endings
        if endings is None or not self.runs:
            return []
        out = [(e.id, e.reach if e.id == aim else None, self._share(self.endings[e.id])) for e in endings.endings]
        return [*out, (LIGHT, endings.light_reach if light else None, self._share(self.light))]

    def hours(self) -> tuple[float, float, float] | None:
        """(least, mean, most) estimated hours a run, or None with no runs."""
        if not self.minutes:
            return None
        return (round(min(self.minutes) / 60, 1), round(sum(self.minutes) / len(self.minutes) / 60, 1),
                round(max(self.minutes) / 60, 1))

    def customer_hours(self) -> float | None:
        """The mean estimated hours a run spends on ordinary customers, or None with no runs."""
        return round(sum(self.customer_minutes) / len(self.customer_minutes) / 60, 1) if self.customer_minutes else None

    def _share(self, n: int) -> float:
        return round(100 * n / self.runs, 1)
