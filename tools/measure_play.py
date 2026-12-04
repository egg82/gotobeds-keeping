"""Minutes of real play per kind of command, from the api's `save.command` log lines in Loki (the figures in
`gotobeds_app/sim/story/measured.py`), read-only.

    cd app && PYTHONPATH=. python ../tools/measure_play.py --loki http://127.0.0.1:3100 --from 2026-11-30 [--to 2026-12-04]

`--loki` is one site's Loki base (`kubectl -n loki port-forward svc/loki 3100`). Each line's `seconds_since` is the gap
before the command; a gap over `play_minutes.AWAY_SECONDS` is time away and is dropped, and a line with no
`seconds_since` (a save's first command) is unmeasured, never zero. A line carries `beat` (`engine.beat_kind`) from
build #533 on; an older line has only the wire kind, grouped under that kind alone with `beat` shown as `-`, and an old
`next` is unmappable. Per (kind, beat) it prints the median, quartiles (inclusive method) and n, in minutes. Only ids,
kinds and seconds are read or written, never player text.

Loki keeps 60 days (`retention_period: 1440h`); save.command lines start 2026-12-02. For older play, or past 60 days,
use play_minutes against the database, which reads in full only saves whose log replays under the current rules."""

import argparse
import logging
import statistics
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, datetime

from play_minutes import AWAY_SECONDS

from gotobeds_app import logs
from gotobeds_app.trace.loki import SELECTOR, parse_pairs, raw_lines

log = logging.getLogger("gotobeds.tools.measure_play")

QUERY = f'{SELECTOR} |= "event=save.command "'
NO_BEAT = "-"
OLD_WIRE_KINDS = {"thread": "keeping", "unthread": "releasing", "call_back": "calling_back", "burn": "forgetting",
                  "introduce_shop": "introduce"}
"""The wire kinds a line without `beat` carries whose readout kind (`engine.BEAT_KINDS`) is spelt differently; every
other wire kind but `next` is spelt the same."""


@dataclass(frozen=True)
class Gap:
    kind: str
    beat: str
    """The readout's kind, or NO_BEAT on a line from before the log named it."""
    seconds: float | None


@dataclass(frozen=True)
class Stat:
    median: float
    q1: float
    q3: float
    n: int


@dataclass
class Measure:
    kept: dict[tuple[str, str], list[float]]
    dropped: int
    away: float
    unmeasured: int


def gap_of(line: str) -> Gap | None:
    """One `save.command` line's kind, beat and gap; None for a line that is not one."""
    pairs = parse_pairs(line)
    if pairs.get("event") != "save.command" or "kind" not in pairs:
        return None
    since = pairs.get("seconds_since")
    try:
        seconds = float(since) if since is not None else None
    except ValueError:
        seconds = None
    beat = pairs.get("beat")
    kind = pairs["kind"] if beat is not None else OLD_WIRE_KINDS.get(pairs["kind"], pairs["kind"])
    return Gap(kind, beat if beat is not None else NO_BEAT, seconds)


def measure(gaps: Sequence[Gap], away: float = AWAY_SECONDS) -> Measure:
    out = Measure({}, 0, 0.0, 0)
    for g in gaps:
        if g.seconds is None:
            out.unmeasured += 1
        elif g.seconds > away:
            out.dropped += 1
            out.away += g.seconds
        else:
            out.kept.setdefault((g.kind, g.beat), []).append(g.seconds)
    return out


def stat(seconds: Sequence[float]) -> Stat:
    """Minutes, to two places; the quartiles by the inclusive method, which a single value gives as itself."""
    mins = [s / 60 for s in seconds]
    q1, _, q3 = statistics.quantiles(mins, n=4, method="inclusive") if len(mins) > 1 else (mins[0],) * 3
    return Stat(round(statistics.median(mins), 2), round(q1, 2), round(q3, 2), len(mins))


def table(m: Measure) -> list[str]:
    lines = [f"{'kind':<14} {'beat':<14} {'median':>7} {'q1':>6} {'q3':>6} {'n':>4}"]
    for (kind, beat), seconds in sorted(m.kept.items()):
        s = stat(seconds)
        lines.append(f"{kind:<14} {beat:<14} {s.median:>7.2f} {s.q1:>6.2f} {s.q3:>6.2f} {s.n:>4}")
    lines.append(f"dropped as away (over {AWAY_SECONDS:g} s): {m.dropped} commands, {m.away / 60:.1f} min")
    lines.append(f"unmeasured (no earlier time): {m.unmeasured} commands")
    return lines


def run(base: str, start: datetime, end: datetime) -> Measure:
    logs.info(log, "measure_play.start", start=start.date(), end=end.date())
    lines = raw_lines([base], QUERY, start, end)
    gaps = [g for g in map(gap_of, lines) if g is not None]
    m = measure(gaps)
    logs.info(log, "measure_play.done", lines=len(lines), commands=len(gaps), kinds=len(m.kept), dropped=m.dropped,
              unmeasured=m.unmeasured)
    return m


def _day(text: str) -> datetime:
    return datetime.fromisoformat(text).replace(tzinfo=UTC)


def main(argv: Sequence[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--loki", required=True, help="one site's Loki base URL")
    parser.add_argument("--from", dest="start", type=_day, required=True, help="first day, UTC (YYYY-MM-DD)")
    parser.add_argument("--to", dest="end", type=_day, default=None, help="end day, UTC, exclusive; default now")
    args = parser.parse_args(argv)
    logs.setup()
    print("\n".join(table(run(args.loki, args.start, args.end or datetime.now(UTC)))))


if __name__ == "__main__":
    main()
