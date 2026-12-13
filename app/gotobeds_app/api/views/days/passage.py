"""The winter passage (`engine/content/kinds/passages.py`; docs/decisions/days.md, "Every played day is worth playing"):
once an ending is fixed, the pass from the ending day says its passage's lines after the composed line, one full
sentence each, and the composed line leaves out the feasts the passage tells."""

from .... import engine
from ....engine.content.kinds.passages import Passage
from ...line_views import LineView, line_view


def passage_of(state: engine.State, world: engine.World, days: list[engine.DayFacts]) -> Passage | None:
    """The fixed ending's passage when `days` start past the ending day; None for any other pass."""
    passed, endings = world.content.days_passed, world.content.endings
    if passed is None or endings is None or state.ending is None or all(d.day != endings.day + 1 for d in days):
        return None
    return next((p for p in passed.passages if p.ending == state.ending.id), None)


def passage_lines(state: engine.State, world: engine.World, days: list[engine.DayFacts]) -> list[LineView]:
    passage = passage_of(state, world, days)
    return [] if passage is None else [line_view(world.content, x.line, state).model_copy(update={"winter": True})
                                       for x in passage.lines]
