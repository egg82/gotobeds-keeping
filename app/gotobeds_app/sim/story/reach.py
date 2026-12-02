"""How often the seeded runs reach each ending, beside the share its row aims at (`reach` on each ending row, and
`light_reach` for the light version of any ending; docs/decisions.md, "Every way and ending has two routes"). A
readout for tuning content, never a failure: when the two disagree, the deadlines, recovery visits and trust sources
move, never the route floor."""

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

    def add(self, run: Run) -> None:
        self.runs += 1
        reached = run.state.ending
        if reached is not None:
            self.endings[reached.id] += 1
            self.light += reached.colouring == LIGHT

    def rows(self, world: World) -> list[tuple[str, float | None, float]]:
        """(ending id, target percent or None, measured percent) per ending row, then `"light"` for the light version."""
        endings = world.content.endings
        if endings is None or not self.runs:
            return []
        out = [(e.id, e.reach, self._share(self.endings[e.id])) for e in endings.endings]
        return [*out, (LIGHT, endings.light_reach, self._share(self.light))]

    def _share(self, n: int) -> float:
        return round(100 * n / self.runs, 1)
