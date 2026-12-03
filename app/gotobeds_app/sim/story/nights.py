"""Night work against open nights over named windows of days (`night_windows.json`): a readout, never a failure.

Night work is whatever the engine lists as workable at night: each commission owed a threading, a releasing, a calling
back or a forgetting (`night_work`, `release_work`, `call_work`, `forget_work`), and each ring on the wall from its due
day until it gives way (`renewals`). Every one takes the whole night (`NIGHT_WORK_HOURS`), so a job is one night's work.
A job is open on a night from the day it is first listed (a ring: its due day) through the earliest of its last day
(its due day, a stayed calling's `stays_until`, a ring's `holds_through`), the night it was worked, and the day before
it left the listing otherwise. A night is open when `is_shut` lets hours be spent in it, read on the first state the run
reaches on that day or later (what shuts a night is known by its morning), so a night waited through counts as open; a
night the run never reached is unknown. Once an ending is fixed nothing is listed."""

import json
from dataclasses import dataclass, field
from pathlib import Path

from gotobeds_app.engine import (Burn, CallBack, Command, Renew, Slot, State, Thread, Unthread, World, call_work,
                                 forget_work, frozen, holds_through, is_shut, night_work, release_work)

WINDOWS_FILE = Path(__file__).with_name("night_windows.json")

type Job = tuple[str, str]
"""(kind, key): a commission's kind of working and its visit, or `"renew"` and the ring with the due day it renews."""


@dataclass(frozen=True)
class Window:
    id: str
    first: int
    last: int

    @property
    def nights(self) -> range:
        return range(self.first, self.last + 1)


def load_windows(path: Path = WINDOWS_FILE) -> tuple[Window, ...]:
    windows = tuple(Window(w["id"], int(w["first"]), int(w["last"])) for w in json.loads(path.read_text())["windows"])
    for w in windows:
        if w.first > w.last:
            raise ValueError(f"night window {w.id}: first day {w.first} is after last day {w.last}")
    return windows


WINDOWS = load_windows()


@dataclass
class Span:
    first: int
    due: int
    gone: int | None = None
    """The day before it left the listing unworked and before its last day, or None."""
    done: int | None = None
    """The night it was worked, or None."""

    def open_on(self, night: int) -> bool:
        return self.first <= night <= min(d for d in (self.due, self.gone, self.done) if d is not None)

    def inside(self, a: int, b: int) -> bool:
        """Every night it could be worked lies in `a`..`b`: from its first day to its last, whenever it was worked."""
        last = self.due if self.gone is None else min(self.due, self.gone)
        return a <= self.first <= last <= b


@dataclass(frozen=True)
class Count:
    """One window of one run: per night the jobs open and whether the night is open (None for a night never reached),
    the distinct jobs open on any night reached, those of them whose last day falls in the window, the open nights, and
    the tightest run of nights inside it."""
    window: Window
    work: tuple[int | None, ...]
    open: tuple[bool | None, ...]
    jobs: int
    due: int
    nights: int
    tightest: tuple[int, int, int] | None = None
    """(jobs that must be done inside a..b less its open nights, a, b) at its largest over every a <= b in the window,
    the shortest run first on a tie; above 0, no way of playing finishes every job in it. None when a night was never
    reached."""

    @property
    def unreached(self) -> int:
        return sum(o is None for o in self.open)

    @property
    def more_work(self) -> bool | None:
        """Whether the window holds more night work than open nights; None when a night of it was never reached."""
        return None if self.unreached else self.jobs > self.nights


def listed(state: State, world: World) -> dict[Job, tuple[int | None, int]]:
    """Every job the night's listings hold on `state`, each with its first day when the job fixes one (a ring's due day;
    None for a commission, open from the day it is first listed) and its last day. Rings are read from the wall."""
    jobs: dict[Job, tuple[int | None, int]] = {}
    jobs.update({("keeping", w.visit): (None, w.due) for w in night_work(state, world)})
    jobs.update({("releasing", w.visit): (None, w.due) for w in release_work(state, world)})
    jobs.update({("calling_back", w.visit): (None, w.due if w.due is not None else w.stays_until or 0)
                 for w in call_work(state, world)})
    jobs.update({("forgetting", w.visit): (None, w.due) for w in forget_work(state, world)})
    if not frozen(state):
        jobs.update({("renew", f"{h.ring}@{h.due}"): (h.due, holds_through(world, h) or 0) for h in state.wall if h.due is not None})
    return jobs


@dataclass
class Nights:
    windows: tuple[Window, ...] = WINDOWS
    spans: dict[Job, Span] = field(default_factory=dict[Job, Span])
    opened: dict[int, bool] = field(default_factory=dict[int, bool])
    """Per window night reached, whether hours could be spent in it."""
    seen: tuple[object, ...] = ()
    """What the listings were last read from, so an unchanged state is not read again."""

    def reach(self, state: State, world: World) -> None:
        where = (state.day, state.ledger, state.wall, state.ending)
        if self.seen and all(a is b or a == b for a, b in zip(where, self.seen)):
            return
        self.seen = where
        now = listed(state, world)
        for job, (first, due) in now.items():
            span = self.spans.setdefault(job, Span(state.day if first is None else first, due))
            span.due = due
        for job, span in self.spans.items():
            if job not in now and span.done is None and span.gone is None and span.due >= state.day:
                span.gone = state.day - 1
        for window in self.windows:
            for night in window.nights:
                if night not in self.opened and state.day >= night:
                    self.opened[night] = not is_shut(state, world, night, Slot.NIGHT)

    def record(self, before: State, command: Command) -> None:
        job = _worked(before, command)
        if job is not None and job in self.spans:
            self.spans[job].done = before.day

    def count(self, window: Window) -> Count:
        reached = [n for n in window.nights if n in self.opened]
        jobs = [s for s in self.spans.values() if any(s.open_on(n) for n in reached)]
        return Count(window, tuple(sum(s.open_on(n) for s in self.spans.values()) if n in self.opened else None
                                   for n in window.nights),
                     tuple(self.opened.get(n) for n in window.nights), len(jobs),
                     sum(s.due <= window.last for s in jobs), sum(self.opened[n] for n in reached),
                     self.tightest(window) if len(reached) == len(window.nights) else None)

    def tightest(self, window: Window) -> tuple[int, int, int]:
        """The run of nights a..b in `window` whose jobs that must be done inside it most outnumber its open nights:
        (that excess, a, b), the shortest run first on a tie, then the earliest."""
        runs = [(a, b) for a in window.nights for b in range(a, window.last + 1)]
        scored = [(sum(s.inside(a, b) for s in self.spans.values()) - sum(self.opened[n] for n in range(a, b + 1)), a, b)
                  for a, b in runs]
        return max(scored, key=lambda t: (t[0], t[1] - t[2], -t[1]))

    def counts(self) -> tuple[Count, ...]:
        return tuple(self.count(w) for w in self.windows)


def _worked(before: State, command: Command) -> Job | None:
    match command:
        case Thread():
            return "keeping", command.visit
        case Unthread():
            return "releasing", command.visit
        case CallBack():
            return "calling_back", command.visit
        case Burn():
            return "forgetting", command.visit
        case Renew():
            due = next((h.due for h in before.wall if h.ring == command.ring), None)
            return "renew", f"{command.ring}@{due}"
        case _:
            return None
