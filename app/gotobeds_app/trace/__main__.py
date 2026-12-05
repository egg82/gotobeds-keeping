"""`python -m gotobeds_app.trace <save> [--follow]`: one save's playthrough as a timeline, one line per entry, its
committed commands (the database DATABASE_URL names) and its page events (the Loki GOTOBEDS_LOKI_URL names) merged in
time order (docs/engineering/saves.md, "Tracing a playthrough"). GOTOBEDS_LOKI_URL may list several Lokis,
comma-separated, one per site. `--follow` keeps polling and prints what arrives; a line Loki ingests late can print
after a later one."""

import argparse
import os
import sys
import time
from collections.abc import Callable, Mapping, Sequence
from datetime import datetime, timedelta, timezone

from ..db import saves as rows
from ..db.engine import connect
from .loki import LokiUnreachable, PageLine, fetch
from .timeline import Entry, line, merge

POLL_S = 5.0
LATE = timedelta(minutes=2)
"""How far back each `--follow` poll looks again, for lines Loki ingested after the previous poll."""

Read = Callable[[], tuple[datetime, list[rows.TimedCommand]]]


def settings(env: Mapping[str, str]) -> tuple[str, list[str]] | str:
    """The database URL and Loki base URLs, or what is missing, said plainly."""
    url = env.get("DATABASE_URL", "")
    lokis = [b.strip() for b in env.get("GOTOBEDS_LOKI_URL", "").split(",") if b.strip()]
    if not url:
        return "DATABASE_URL is not set: name the game's database"
    if not lokis:
        return ("GOTOBEDS_LOKI_URL is not set: name the Loki that holds the api's logs, e.g. after "
                "`kubectl -n loki port-forward svc/loki 3100`, GOTOBEDS_LOKI_URL=http://127.0.0.1:3100")
    return url, lokis


def follow(read: Read, events: Callable[[datetime], list[PageLine]], out: Callable[[str], None], polls: int | None) -> None:
    """Prints the whole timeline, then each poll's new entries; `polls` bounds the loop (None: until interrupted)."""
    shown_commands, shown_lines = -1, set[str]()
    looked: datetime | None = None
    while polls is None or polls > 0:
        started, log = read()
        now = datetime.now(timezone.utc)
        found = events(started if looked is None else max(started, looked - LATE))
        fresh_log = [c for c in log if c.position > shown_commands]
        fresh_lines = [p for p in found if p.raw not in shown_lines]
        for entry in merge(fresh_log, fresh_lines):
            out(line(entry))
        shown_commands = max([shown_commands, *(c.position for c in log)])
        shown_lines |= {p.raw for p in fresh_lines}
        looked = now
        if polls is not None:
            polls -= 1
            if polls == 0:
                return
        time.sleep(POLL_S)


def timeline(read: Read, events: Callable[[datetime], list[PageLine]]) -> list[Entry]:
    started, log = read()
    return merge(log, events(started))


def main(argv: Sequence[str] | None = None, env: Mapping[str, str] = os.environ) -> int:
    parser = argparse.ArgumentParser(prog="python -m gotobeds_app.trace", description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("save", type=int, help="the save's id")
    parser.add_argument("--follow", action="store_true", help="keep polling for new entries until interrupted")
    args = parser.parse_args(argv)
    found = settings(env)
    if isinstance(found, str):
        print(found, file=sys.stderr)
        return 2
    url, lokis = found
    db = connect(url)

    def read() -> tuple[datetime, list[rows.TimedCommand]]:
        with db.engine.connect() as conn:
            got = rows.timed_log(conn, args.save)
        if got is None:
            raise SystemExit(f"no such save: {args.save}")
        return got[0].created_at, got[1]

    def events(start: datetime) -> list[PageLine]:
        return fetch(lokis, args.save, start, datetime.now(timezone.utc))

    try:
        if args.follow:
            follow(read, events, lambda text: print(text, flush=True), None)
        else:
            print("\n".join(line(e) for e in timeline(read, events)))
    except LokiUnreachable as ex:
        print(f"Loki cannot be reached: {ex}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        pass
    finally:
        db.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
