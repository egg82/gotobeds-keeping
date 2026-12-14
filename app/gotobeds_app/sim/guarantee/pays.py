"""What the runs paid the cart's lots with, and which designed squeezes bound (`trades.py`), as the fields a log line
carries: a readout, never a failure."""

from collections import Counter
from collections.abc import Sequence

from gotobeds_app.engine import World

from .lapses import Lapses
from .trades import Trades, squeeze_keys

FIRST_WEEK = 7
"""The last day of the first week, where the obliging player should meet a forced choice (#990)."""


def field_of(squeeze: str) -> str:
    return squeeze.replace(":", "_")


def paid_fields(trades: Trades, world: World) -> dict[str, int]:
    """Lots bought, and per thing that paid one, how many it paid."""
    paid = Counter(p for p, _ in trades.paid)
    return {"lots": trades.bought, **{f"paid_{p}": n for p, n in sorted(paid.items())}}


def run_fields(trades: Trades, world: World) -> dict[str, int | str]:
    """One run's lots by what paid them, and each squeeze's outcome."""
    return {**paid_fields(trades, world), **{f"squeeze_{field_of(k)}": o for k, o in trades.squeezes(world).items()}}


def policy_rows(runs: Sequence[Trades], world: World) -> list[dict[str, int | str]]:
    """Over a policy's runs: a row of lots by what paid them, then a row per squeeze with the runs it bound in, was paid
    around in and never met in; of those it bound in, the runs that paid with the item and the runs that let the lot go."""
    paid = Counter(p for t in runs for p, _ in t.paid)
    rows: list[dict[str, int | str]] = [{"runs": len(runs), "lots": sum(t.bought for t in runs),
                                          **{f"paid_{p}": n for p, n in sorted(paid.items())}}]
    outcomes = [t.squeezes(world) for t in runs]
    for key in squeeze_keys(world):
        count = Counter(o[key] for o in outcomes)
        settled = Counter(s.get(key) for s in (t.settled(world) for t in runs))
        rows.append({"squeeze": key, "runs": len(runs), "bound": count["bound"], "paid": settled["paid"], "let_go": settled["let_go"],
                     "around": count["around"], "never": count["never"]})
    return rows


def settled_rows(runs: Sequence[Lapses]) -> list[dict[str, int | str]]:
    """Over a policy's runs: per season, the promises they let go and those that lapsed, the commissions never diagnosed
    and the keepings that gave way; then the runs that let one go in the first week, and the earliest day any let one go."""
    seasons = dict.fromkeys(s for r in runs for s in (*r.let_go, *r.lapsed, *r.undiagnosed, *r.gave_way))
    rows: list[dict[str, int | str]] = [{"season": s, "runs": len(runs), "let_go": sum(r.let_go[s] for r in runs),
                                         "lapsed": sum(r.lapsed[s] for r in runs),
                                         "undiagnosed": sum(r.undiagnosed[s] for r in runs),
                                         "gave_way": sum(r.gave_way[s] for r in runs)} for s in seasons]
    week = sum(r.first_let_go is not None and r.first_let_go <= FIRST_WEEK for r in runs)
    first = min((r.first_let_go for r in runs if r.first_let_go is not None), default=None)
    return [*rows, {"season": "-", "runs": len(runs), "first_week_runs": week, "earliest": "-" if first is None else first}]


def declined_rows(runs: Sequence[Lapses]) -> list[dict[str, int | str]]:
    """Over a policy's runs: per reason, week and kind of promise, the promises turned down at the counter."""
    total = sum((r.declined for r in runs), Counter[tuple[str, int, str]]())
    return [{"why": why, "week": week, "kind": kind, "runs": len(runs), "declined": n}
            for (why, week, kind), n in sorted(total.items())]
