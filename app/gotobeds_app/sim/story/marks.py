"""Every played week shows a mark (docs/decisions/principles.md, "Every choice leaves a mark the player can see or
hear"): each player policy, every variant at seed 1, is played to the morning after the ending day, and its **story
weeks** with no mark are counted. A story week is an ISO calendar week holding a played day of the content (one with
an entry in `days.json`) before the ending day; a week played only because the ledger is open has nothing placed in it,
so no mark could go there. A break day's week (a played day with nothing placed but its customers, `docs/year.md`)
must show a mark in every run, whatever the floor. A mark is a visit or scene whose `when` is one (`content/marks/`), on the day it first
reached the counter, or such a news line on the day it was said.

The empty weeks of each policy's runs, summed, may not rise above that policy's floor in `marks_floor.json`, and a
policy under its floor fails too until the floor is lowered to it: the floor only tightens, toward none."""

import json
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from gotobeds_app.content import Library
from gotobeds_app.content.marks import mark_beats, mark_news
from gotobeds_app.engine import Calendar

from ..branches.pool import map_forked
from ..policies import Policy, load_policies, variants
from ..policies.runs import ending_day, policy_player
from ..run import Failure, Run, play
from ..violation import MARK_DENSITY, Violation

FLOOR_FILE = Path(__file__).with_name("marks_floor.json")
SEED = 1


@dataclass(frozen=True)
class Density:
    """One policy's runs: how many, their story weeks and those with no mark, summed, and the most in one run."""
    policy: str
    runs: int
    weeks: int
    empty: int
    worst: int
    bare_breaks: tuple[int, ...] = ()
    """Break days (played days with nothing placed but customers) a run played whose week showed no mark: each must show one."""


def _week(calendar: Calendar, day: int) -> tuple[int, int]:
    found: date = calendar.date_of(day)
    return found.isocalendar()[0], found.isocalendar()[1]


def empty_weeks(calendar: Calendar, story_days: Iterable[int], mark_days: Iterable[int], end: int) -> tuple[int, int]:
    """The story weeks holding a day of `story_days` before `end`, and how many of them hold no day of `mark_days`."""
    weeks = {_week(calendar, d) for d in story_days if d < end}
    marked = {_week(calendar, d) for d in mark_days if d < end}
    return len(weeks), len(weeks - marked)


def bare_breaks(calendar: Calendar, breaks: Iterable[int], played: Iterable[int], mark_days: Iterable[int]) -> list[int]:
    """The break days among `played` whose week holds no day of `mark_days`."""
    marked = {_week(calendar, d) for d in mark_days}
    return sorted(d for d in set(breaks) & set(played) if _week(calendar, d) not in marked)


def break_days(library: Library) -> frozenset[int]:
    """The played days that place nothing but the morning's customers (`docs/year.md`, the break days)."""
    return frozenset(d.day for d in library.content.days.played if not any(d.beats.values()) and d.customers)


def mark_days(run: Run, beats: frozenset[str], news: frozenset[str]) -> list[int]:
    """The days `run` met a mark on."""
    return [*(d for b, d in run.readout.first_came.items() if b in beats), *(d for _, line, d in run.state.said if line in news)]


def _played(library: Library, job: tuple[Policy, str | None]) -> Run:
    policy, aim = job
    world = library.world()
    name = policy.name if aim is None else f"{policy.name}:{aim}"
    return play(library, SEED, name, ending_day(world), using=policy_player(world, policy, aim, SEED), checked=False)


def measure_density(library: Library, jobs: int = 1) -> list[Density]:
    """Each policy's density over its runs, every variant at `SEED`."""
    world = library.world()
    plays = [(p, aim) for p in load_policies() for aim in variants(world, p)]
    beats, news, end = mark_beats(library), mark_news(library), ending_day(world) - 1
    found: dict[str, list[tuple[int, int]]] = {}
    bare: dict[str, list[int]] = {}
    breaks = break_days(library)
    for (policy, _), run in zip(plays, map_forked(library, _played, plays, jobs), strict=True):
        met = mark_days(run, beats, news)
        found.setdefault(policy.name, []).append(empty_weeks(library.calendar, run.readout.played_days, met, end))
        bare.setdefault(policy.name, []).extend(bare_breaks(library.calendar, breaks, run.readout.played_days, met))
    return [Density(p, len(rs), sum(w for w, _ in rs), sum(e for _, e in rs), max(e for _, e in rs), tuple(sorted(set(bare[p]))))
            for p, rs in found.items()]


def load_floor(path: Path = FLOOR_FILE) -> dict[str, int]:
    return {str(k): int(v) for k, v in json.loads(path.read_text())["floor"].items()}


def density_failures(found: list[Density], floor: dict[str, int]) -> list[Failure]:
    """A failure for each policy whose empty story weeks are over its floor, under it (lower the floor), or with no
    floor, and for each floor naming no policy played."""
    out: list[str] = []
    for d in found:
        held = floor.get(d.policy)
        if held is None:
            out.append(f"{d.policy} has no floor in marks_floor.json ({d.empty} empty story weeks)")
        elif d.empty > held:
            out.append(f"{d.policy} has {d.empty} story weeks with no mark over its runs, over its floor of {held}")
        elif d.empty < held:
            out.append(f"{d.policy} has {d.empty} story weeks with no mark, under its floor of {held}: lower the floor to {d.empty}")
    out += [f"marks_floor.json names {p}, which no policy plays" for p in floor.keys() - {d.policy for d in found}]
    out += [f"{d.policy} played break days {list(d.bare_breaks)} in weeks with no mark" for d in found if d.bare_breaks]
    return [Failure(SEED, "marks", Violation(MARK_DENSITY, detail), ()) for detail in out]
