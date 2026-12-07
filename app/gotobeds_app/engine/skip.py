"""The skip (docs/decisions/days.md, "Every played day is worth playing"): made by the game, never commanded. Whenever
the ledger is empty the game passes days freely to the next played day; after an arc's last day this is the chapter
skip, ending on that day's `skip_line`. It is part of ending a night: `preview_end_slot` asks `chapter_skip` and
`EndSlot` lands where the preview says.

A night's end skips when all hold: a later played day exists and is not tomorrow; the ledger as tomorrow begins
(after tonight's beats are let go and past-due commissions lapse) is empty, and no lapsed calling back still stays callable
(`back_room/call.py`, `staying`); and no ring on the wall would hang slack on
a day the skip passes, since a slack ring is work open and one left past its last day gives way unseen. The skip passes every day from tomorrow
through the day before that played day without play, and play lands on its morning. Otherwise there is no skip: with
anything open, or with no later played day in content, the night ends on tomorrow as any night does. Once an ending is
fixed the ledger and the wall are frozen (`endings/after.py`), so neither stops a skip.

A day that is a beat though nothing is placed on it stops a skip and a wait too (`stop_day`): Ebba's arrival at the
back step (`marsh/figure.py`), the walk's dawn (`standing/costs.py`) and a day on which the Assessor's visit reaches a stage, when
no played morning carries it (`marsh/assessor.py`, `own_day`)."""

from dataclasses import dataclass

from .marsh.assessor import own_day
from .marsh.figure import arrival_day
from .passing.kept import Kept
from .standing.costs import walk_day
from .state import Hung, Open, State
from .world import World


@dataclass(frozen=True)
class ChapterSkip:
    days: tuple[int, ...]
    """The days passed without play, tomorrow through the day before `arrives`, in order; never empty."""
    arrives: int
    """The next played day, whose morning play lands on."""
    line: str | None
    """The `skip_line` of the last played day on or before the night, in the shop's voice, when that day ends an arc;
    None otherwise (the server then composes the line from what passed, `api/views/days/passed.py`)."""


def chapter_skip(world: World, night: int, open_at_dawn: tuple[Open, ...], wall: tuple[Hung, ...],
                 stop: int | None = None) -> ChapterSkip | None:
    """The skip that ending the night of day `night` makes, or None; `open_at_dawn` is the ledger as the next day
    begins and `wall` the rings hanging. `stop` is a day that is a beat though nothing is placed on it (Ebba's arrival at
    the back step): a skip reaching it lands there. Pure."""
    played = world.content.days.played
    arc = next((d for d in reversed(played) if d.day <= night), None)
    ahead = next((d for d in played if d.day > night), None)
    if ahead is None or ahead.day == night + 1 or open_at_dawn or any(h.due is not None and h.due < ahead.day for h in wall):
        return None
    lands = stop if stop is not None and night < stop < ahead.day else ahead.day
    if lands == night + 1:
        return None
    return ChapterSkip(tuple(range(night + 1, lands)), lands, None if arc is None else arc.skip_line)


_stops = Kept[None, int | None]()


def stop_day(state: State, world: World) -> int | None:
    """The first day after today that is a beat with nothing placed on it: Ebba's arrival, the walk's dawn or a stage's
    own day; None. Kept per state: each feast's and event's wait preview asks it of the same one."""
    kept = _stops.of(state, world)
    if None not in kept:
        kept[None] = _stop_day(state, world)
    return kept[None]


def _stop_day(state: State, world: World) -> int | None:
    days = (arrival_day(state), walk_day(state, world), own_day(state, world))
    return min((d for d in days if d is not None and d > state.day), default=None)
