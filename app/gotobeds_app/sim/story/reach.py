"""How often one policy's runs reach each ending, beside the share its row aims at (`reach` on the ending row the policy
aims at, and `light_reach` for the light version of any ending, held against the careful policy; `policies/`,
docs/decisions/trust.md, "Every way and ending has two routes"). A readout for tuning content, never a failure against the target (a floor that only tightens holds each aimed row,
`policies/reach_floor.py`): when the
two disagree, the deadlines, recovery visits and trust sources move, never the route floor."""

from collections import Counter
from dataclasses import dataclass, field

from gotobeds_app.engine import World

from ..guarantee.lapses import Lapses
from ..guarantee.trades import Trades
from ..run import Run
from .measured import MEASURED
from .pacing import CUSTOMER, Pacing

LIGHT = "light"


@dataclass
class Reach:
    runs: int = 0
    exempt: int = 0
    """Acceptance forks its runs forgave for a book absence decided after the acceptance (`guarantee/exempt.py`)."""
    endings: Counter[str] = field(default_factory=Counter[str])
    light: int = 0
    minutes: list[float] = field(default_factory=list[float])
    """Each run's estimated minutes (`readout.py`), for the hours readout."""
    customer_minutes: list[float] = field(default_factory=list[float])
    """Of those, each run's minutes on the front room's ordinary customers."""

    measured_minutes: list[float] = field(default_factory=list[float])
    """Each run's minutes at real play's medians, over the kinds measured (`measured.py`)."""
    unmeasured: list[Counter[str]] = field(default_factory=list[Counter[str]])
    """Each run's commands applied that real play has not measured, by kind."""
    pacing: list[Pacing] = field(default_factory=list[Pacing])
    """Each run's minutes by season and kind of command, for the pacing readout."""

    trades: list[Trades] = field(default_factory=list[Trades])
    """Each run's cart readout: the lots bought, what paid them and the squeezes that bound (`guarantee/pays.py`)."""
    lapses: list[Lapses] = field(default_factory=list[Lapses])
    """Each run's commissions let go by its choice and lapsed, per season (`guarantee/lapses.py`)."""

    seasons: dict[str, list[tuple[int, int, int, int, int, int, int]]] = field(
        default_factory=dict[str, list[tuple[int, int, int, int, int, int, int]]])
    """Per season, each run's (ordinary customers drawn, written, slots short of the written count, repeats, villagers who
    came, spread between the villagers with visits left, and that spread leaving out those the days away explain)."""

    def add(self, run: Run) -> None:
        self.runs += 1
        self.exempt += run.readout.exempt_book
        for season, (came, repeats) in run.readout.customer_repeats().items():
            self.seasons.setdefault(season, []).append(
                (came, run.readout.written.get(season, 0), run.readout.short.get(season, 0), repeats,
                 len(run.readout.rounds.came.get(season, ())), run.readout.rounds.spread.get(season, 0), run.readout.rounds.spread_clear.get(season, 0)))
        self.trades.append(run.readout.trades)
        self.lapses.append(run.readout.lapses)
        self.minutes.append(run.readout.minutes)
        self.pacing.append(run.readout.pacing)
        self.measured_minutes.append(run.readout.measured_minutes)
        self.unmeasured.append(run.readout.unmeasured)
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

    def measured_hours(self) -> float | None:
        """The mean hours a run takes at real play's medians, over the kinds it has measured only (partial while
        `unpriced_kinds` is above 0), or None with no runs. Never blended with `hours`."""
        return round(sum(self.measured_minutes) / len(self.measured_minutes) / 60, 1) if self.measured_minutes else None

    def unpriced_kinds(self) -> int:
        """The kinds some run applied that real play has not measured: what `measured_hours` leaves out."""
        return len({k for u in self.unmeasured for k in u})

    def pacing_rows(self) -> list[dict[str, str | float | int]]:
        """Per (season, kind) over the runs, the mean commands a run and its hours at the model's prices (`hours_model`)
        and at real play's (`hours_measured`, or `unpriced` for a kind it has not measured, with `source=model` instead
        of `source=measured n=<n>` and its median and quartiles in minutes); then per season a `total` row with both
        totals and `unpriced_kinds`, the kinds left out of the measured one. A run that never reached the pair counts as
        none. A readout, never a failure."""
        keys = sorted({k for p in self.pacing for k in p.commands})
        n = len(self.pacing)
        out: list[dict[str, str | float | int]] = []
        for season, kind in keys:
            real = MEASURED.get(kind.removeprefix(CUSTOMER))
            row: dict[str, str | float | int] = {"season": season, "kind": kind, "source": "model" if real is None else "measured"}
            if real is not None:
                row |= {"n": real.n, "median": real.median, "iqr": f"{real.q1:g}-{real.q3:g}"}
            row["hours_model"] = round(sum(p.model[season, kind] for p in self.pacing) / n / 60, 2)
            row["hours_measured"] = "unpriced" if real is None else round(
                sum(p.measured[season, kind] for p in self.pacing) / n / 60, 2)
            out.append(row | {"commands": round(sum(p.commands[season, kind] for p in self.pacing) / n, 1)})
        for season in sorted({s for s, _ in keys}):
            rows = [r for r in out if r["season"] == season]
            out.append({"season": season, "kind": "total",
                        "hours_model": round(sum(p.model[k] for p in self.pacing for k in p.model if k[0] == season) / n / 60, 2),
                        "hours_measured": round(sum(p.measured[k] for p in self.pacing for k in p.measured if k[0] == season) / n / 60, 2),
                        "unpriced_kinds": sum(r["source"] == "model" for r in rows),
                        "commands": round(sum(float(r["commands"]) for r in rows), 1)})
        return out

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
