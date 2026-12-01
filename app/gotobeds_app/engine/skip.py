"""The chapter skip (docs/decisions.md, "Every played day is worth playing"): made by the game, never commanded. It is part
of ending a night: `preview_end_slot` asks `chapter_skip` and `EndSlot` lands where the preview says.

A night's end skips when all hold: the last played day on or before tonight has `ends_arc`; a later played day exists
and is not tomorrow; and the ledger as tomorrow begins (after tonight's beats are let go and past-due commissions
lapse) is empty. The skip passes every day from tomorrow through the day before that played day without play, and play
lands on its morning. Otherwise there is no skip: with anything open, or with no later played day in content, the night
ends on tomorrow as any night does."""

from dataclasses import dataclass

from .state import Open
from .world import World


@dataclass(frozen=True)
class ChapterSkip:
    days: tuple[int, ...]
    """The days passed without play, tomorrow through the day before `arrives`, in order; never empty."""
    arrives: int
    """The next played day, whose morning play lands on."""
    line: str | None
    """The arc-ending played day's `skip_line`, in the shop's voice (None only in content that skipped the checks)."""


def chapter_skip(world: World, night: int, open_at_dawn: tuple[Open, ...]) -> ChapterSkip | None:
    """The skip that ending the night of day `night` makes, or None; `open_at_dawn` is the ledger as the next day
    begins. Pure."""
    played = world.content.days.played
    arc = next((d for d in reversed(played) if d.day <= night), None)
    ahead = next((d for d in played if d.day > night), None)
    if arc is None or not arc.ends_arc or ahead is None or ahead.day == night + 1 or open_at_dawn:
        return None
    return ChapterSkip(tuple(range(night + 1, ahead.day)), ahead.day, arc.skip_line)
