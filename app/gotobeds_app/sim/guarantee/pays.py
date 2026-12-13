"""What the runs paid the cart's lots with, and which designed squeezes bound (`trades.py`), as the fields a log line
carries: a readout, never a failure."""

from collections import Counter
from collections.abc import Sequence

from gotobeds_app.engine import World

from .trades import Trades, squeeze_keys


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
    around in and never met in."""
    paid = Counter(p for t in runs for p, _ in t.paid)
    rows: list[dict[str, int | str]] = [{"runs": len(runs), "lots": sum(t.bought for t in runs),
                                          **{f"paid_{p}": n for p, n in sorted(paid.items())}}]
    outcomes = [t.squeezes(world) for t in runs]
    for key in squeeze_keys(world):
        count = Counter(o[key] for o in outcomes)
        rows.append({"squeeze": key, "runs": len(runs), "bound": count["bound"], "around": count["around"], "never": count["never"]})
    return rows
