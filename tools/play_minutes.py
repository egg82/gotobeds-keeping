"""How long real play takes, per kind of beat, from when each command was committed (docs/engineering/simulator.md, "Play time").

    cd app && PYTHONPATH=. python ../tools/play_minutes.py --database "$DATABASE_URL" [--save ID ...]

With no `--save`, every save that has a timed command is read. The time before a command, since the save's previous
one, is charged to that command: reading a table and pencilling come before a serve, reading a scene before the Next
that closes it. A gap longer than AWAY_SECONDS is the player away from the game and is dropped, counted per save. A
command with no earlier time (a save's first, or one either side of a row older than the times) is unmeasured, never
counted as zero. Each kind's mean is printed as the suggested value beside the readout constant that prices it
(`sim/readout.py`), which charges each command by the same kinds (`beat_kind`).

A Next carries no payload, so whether it saw a scene, let a visit go or closed a terms asking is read from its replay;
a log this checkout's content refuses leaves its later Nexts as `next_unreplayed`, which no constant prices.

This tool reads a save's whole log, so it reads in full only saves whose log replays under the current rules. A save
played across a rules change is carried by its checkpoint, not its log (docs/decisions/days.md, "The game is deterministic;
chance decides flavour only"), and its log may stop replaying partway."""

import argparse
from collections.abc import Sequence
from dataclasses import dataclass, field
from datetime import datetime

from gotobeds_app import engine
from gotobeds_app.db import saves as rows
from gotobeds_app.db.engine import connect
from gotobeds_app.services import shipped
from gotobeds_app.engine import BEAT_KINDS as KINDS, beat_kind
from gotobeds_app.sim.readout import MINUTES

AWAY_SECONDS = 900.0
"""A gap between two commands longer than this is time away from the game, not play."""

UNREPLAYED = "next_unreplayed"


def beat_kinds(seed: int, log: Sequence[rows.TimedCommand], world: engine.World) -> list[str]:
    """Each command's kind as the readout prices it, replaying the log from `seed`; once a command is refused, a Next is
    `UNREPLAYED` and an unknown command its stored kind."""
    state: engine.State | None = engine.new_game(seed, world)
    kinds: list[str] = []
    for c in log:
        try:
            command = engine.from_wire(c.kind, c.payload)
        except engine.Refused:
            state = None
            kinds.append(c.kind)
            continue
        before, state = state, None
        if before is not None:
            try:
                state = engine.apply(before, command, world)
            except engine.Refused:
                pass
        if before is not None and state is not None:
            kinds.append(beat_kind(command, before, state))
        else:
            kinds.append(UNREPLAYED if isinstance(command, engine.Next) else KINDS[type(command)])
    return kinds


@dataclass
class SaveTimes:
    save_id: int
    commands: int
    unmeasured: int = 0
    """Commands with no earlier time to measure from."""
    dropped: int = 0
    """Gaps longer than the away limit."""
    away: float = 0.0
    """Seconds those dropped gaps held."""
    seconds: dict[str, list[float]] = field(default_factory=dict[str, list[float]])
    """Per beat kind, the kept gap before each command of that kind."""


def measure(save_id: int, kinds: Sequence[str], stamps: Sequence[datetime | None],
            away: float = AWAY_SECONDS) -> SaveTimes:
    """One save's gaps, charged to the command each one ends, with gaps over `away` dropped."""
    out = SaveTimes(save_id, len(kinds))
    for i, (kind, stamp) in enumerate(zip(kinds, stamps, strict=True)):
        before = stamps[i - 1] if i else None
        if stamp is None or before is None:
            out.unmeasured += 1
            continue
        gap = (stamp - before).total_seconds()
        if gap > away:
            out.dropped += 1
            out.away += gap
            continue
        out.seconds.setdefault(kind, []).append(gap)
    return out


@dataclass(frozen=True)
class Row:
    kind: str
    commands: int
    minutes: float
    """Mean minutes per command of the kind: the suggested constant."""
    current: tuple[str, float] | None


def suggest(measured: Sequence[SaveTimes]) -> list[Row]:
    """Per beat kind across every save, the mean minutes per command beside the constant pricing it now."""
    pooled: dict[str, list[float]] = {}
    for save in measured:
        for kind, gaps in save.seconds.items():
            pooled.setdefault(kind, []).extend(gaps)
    order = [*(k for k in MINUTES if k in pooled), *sorted(k for k in pooled if k not in MINUTES)]
    return [Row(k, len(pooled[k]), round(sum(pooled[k]) / len(pooled[k]) / 60, 2),
                (f"MINUTES_{k.upper()}", MINUTES[k]) if k in MINUTES else None) for k in order]


def report(measured: Sequence[SaveTimes], away: float = AWAY_SECONDS) -> list[str]:
    lines = [f"AWAY_SECONDS={away:g}: a longer gap is time away from the game and is dropped"]
    for s in measured:
        lines.append(f"save {s.save_id}: {s.commands} commands, {s.commands - s.unmeasured} measured, "
                     f"{s.unmeasured} unmeasured, {s.dropped} gaps dropped as away ({s.away / 60:.1f} min)")
    lines.append(f"{'kind':<16} {'commands':>8} {'suggested_min':>13}  {'readout constant':<22} {'current':>7}")
    for r in suggest(measured):
        name, value = r.current if r.current is not None else ("-", None)
        lines.append(f"{r.kind:<16} {r.commands:>8} {r.minutes:>13.2f}  {name:<22} "
                     f"{'-' if value is None else f'{value:g}':>7}")
    return lines


def read(url: str, save_ids: Sequence[int]) -> list[SaveTimes]:
    world = shipped().world()
    db = connect(url)
    try:
        with db.engine.connect() as conn:
            ids = save_ids or rows.timed_ids(conn)
            found = [(i, rows.timed_log(conn, i)) for i in ids]
    finally:
        db.close()
    missing = [i for i, f in found if f is None]
    if missing:
        raise SystemExit(f"no such save: {missing}")
    return [measure(head.id, beat_kinds(head.seed, log, world), [c.committed_at for c in log])
            for _, f in found if f is not None for head, log in (f,)]


def main(argv: Sequence[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--database", required=True, help="the game's database, as DATABASE_URL names it")
    parser.add_argument("--save", type=int, action="append", default=[], help="a save id; repeat for several")
    args = parser.parse_args(argv)
    print("\n".join(report(read(args.database, args.save))))


if __name__ == "__main__":
    main()
