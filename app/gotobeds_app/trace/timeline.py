"""One save's playthrough as one timeline: its committed commands and its page events, ordered by time."""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime, timezone

from ..db.saves import TimedCommand
from .loki import PageLine


@dataclass(frozen=True)
class Entry:
    at: datetime | None
    """None for a command written before commit times were kept: it sorts first, its time unknown."""
    source: str
    """"command" or "page"."""
    text: str


def of_command(c: TimedCommand) -> Entry:
    return Entry(c.committed_at, "command", f"#{c.position} {c.kind}")


def of_page(p: PageLine) -> Entry:
    kind = p.fields.get("kind", "?")
    rest = " ".join(f"{k}={v}" for k, v in p.fields.items() if k not in ("kind", "save"))
    return Entry(p.at, "page", f"{kind} {rest}".rstrip())


def merge(commands: Sequence[TimedCommand], events: Sequence[PageLine]) -> list[Entry]:
    """Every command and event once, in time order; at the same instant a command comes before an event, and commands
    keep their log order."""
    untimed = [of_command(c) for c in commands if c.committed_at is None]
    timed = [(c.committed_at, 0, i, of_command(c)) for i, c in enumerate(commands) if c.committed_at is not None]
    timed += [(p.at, 1, i, of_page(p)) for i, p in enumerate(events)]
    return untimed + [e for *_, e in sorted(timed, key=lambda t: (t[0], t[1], t[2]))]


def line(e: Entry) -> str:
    if e.at is None:
        when = f"{'time unknown':<24}"
    else:
        utc = e.at.astimezone(timezone.utc)
        when = utc.strftime("%Y-%m-%dT%H:%M:%S.") + f"{utc.microsecond // 1000:03d}Z"
    return f"{when}  {e.source:<7}  {e.text}"
