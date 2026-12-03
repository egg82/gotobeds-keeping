"""How often one policy's runs reach each ending, beside the share its row aims at (`reach` on the ending row the policy
aims at, and `light_reach` for the light version of any ending, held against the careful policy; `policies/`,
docs/decisions.md, "Every way and ending has two routes"). A readout for tuning content, never a failure: when the two
disagree, the deadlines, recovery visits and trust sources move, never the route floor."""

from collections import Counter
from dataclasses import dataclass, field

from gotobeds_app.engine import World

from ..run import Run
from ..readout import MEASURED_N
from .pacing import CUSTOMER, Pacing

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

    unpriced: list[Counter[str]] = field(default_factory=list[Counter[str]])
    """Each run's commands applied with no price, by kind (`readout.py`)."""
    pacing: list[Pacing] = field(default_factory=list[Pacing])
    """Each run's minutes by season and kind of command, for the pacing readout."""

    seasons: dict[str, list[tuple[int, int, int, int, int, int, int]]] = field(
        default_factory=dict[str, list[tuple[int, int, int, int, int, int, int]]])
    """Per season, each run's (ordinary customers drawn, written, slots short of the written count, repeats, villagers who
    came, spread between the villagers with visits left, and that spread leaving out those the days away explain)."""

    def add(self, run: Run) -> None:
        self.runs += 1
        for season, (came, repeats) in run.readout.customer_repeats().items():
            self.seasons.setdefault(season, []).append(
                (came, run.readout.written.get(season, 0), run.readout.short.get(season, 0), repeats,
                 len(run.readout.rounds.came.get(season, ())), run.readout.rounds.spread.get(season, 0), run.readout.rounds.spread_clear.get(season, 0)))
        self.minutes.append(run.readout.minutes)
        self.pacing.append(run.readout.pacing)
        self.unpriced.append(run.readout.unpriced)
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

    def pacing_rows(self) -> list[dict[str, str | float | int]]:
        """Per (season, kind) over the runs: the mean hours and mean commands a run, and where the price came from
        (`source=measured` with the `n` it was taken over, or `source=unpriced` with `hours=unpriced`); then per season a
        `total` row summing the priced kinds, with `unpriced_kinds` the kinds left out of it. A run that never reached the
        pair counts as none. A readout, never a failure."""
        keys = sorted({k for p in self.pacing for k in p.commands})
        unpriced = {k for p in self.pacing for k in p.unpriced}
        n = len(self.pacing)
        out: list[dict[str, str | float | int]] = []
        for season, kind in keys:
            row: dict[str, str | float | int] = {"season": season, "kind": kind}
            if (season, kind) in unpriced:
                row |= {"hours": "unpriced", "source": "unpriced"}
            else:
                row |= {"hours": round(sum(p.minutes.get((season, kind), 0.0) for p in self.pacing) / n / 60, 2),
                        "source": "measured", "n": MEASURED_N[kind.removeprefix(CUSTOMER)]}
            out.append(row | {"commands": round(sum(p.commands[season, kind] for p in self.pacing) / n, 1)})
        for season in sorted({s for s, _ in keys}):
            rows = [r for r in out if r["season"] == season]
            out.append({"season": season, "kind": "total",
                        "hours": round(sum(float(r["hours"]) for r in rows if r["source"] == "measured"), 2),
                        "unpriced_kinds": sum(r["source"] == "unpriced" for r in rows),
                        "commands": round(sum(float(r["commands"]) for r in rows), 1)})
        return out

    def unpriced_kinds(self) -> int:
        """The kinds some run applied that have no price, so `hours` is partial by what they took."""
        return len({k for u in self.unpriced for k in u})

    def customers(self) -> list[dict[str, str | int | float]]:
        """Per season, the ordinary customers over the runs, as `sim.customers_season` fields: runs, drawn and written
        (mean, and least drawn), slots short of the written count (mean, most), repeats (most), villagers who came (mean) and
        the spread between those with visits left (mean, most), and the mean of it leaving out those the days away explain. A readout, never a failure."""
        out: list[dict[str, str | int | float]] = []
        for season, rows in sorted(self.seasons.items()):
            n = len(rows)
            out.append({"season": season, "runs": n, "drawn": round(sum(r[0] for r in rows) / n, 1), "drawn_least": min(r[0] for r in rows),
                        "written": round(sum(r[1] for r in rows) / n, 1), "short": round(sum(r[2] for r in rows) / n, 1),
                        "short_most": max(r[2] for r in rows), "repeats_most": max(r[3] for r in rows),
                        "villagers": round(sum(r[4] for r in rows) / n, 1), "spread": round(sum(r[5] for r in rows) / n, 1),
                        "spread_most": max(r[5] for r in rows),
                        "spread_clear": round(sum(r[6] for r in rows) / n, 1)})
        return out

    def _share(self, n: int) -> float:
        return round(100 * n / self.runs, 1)
