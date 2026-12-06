"""What a diagnosis visit says at the counter after its opening: the request lines, then one news line.

The news is chosen from the visit's candidates in order. A candidate with a `when` is said at most once a save: it is
taken while its `when` holds and no visit has said it, and the visit then keeps it (written to `State.said` when the
visit comes to the counter, `with_news_said`, as `said.py` records). The last candidate has no `when` and repeats freely.
No chance is involved."""

from ..content import Visit
from ..passing.beat_state import holds
from ..standing.years_line import keyed, note_shown
from ..state import State
from ..world import World
from .order import counter
from .said import note_said, said_at, was_said


def news_line(state: State, world: World, visit: Visit) -> str | None:
    """The visit's news now, or None for a visit with no news."""
    kept = said_at(state, visit.id)
    if kept is not None and any(n.line == kept for n in visit.news):
        return kept
    return next((n.line for n in visit.news if n.when is None or (not was_said(state, n.line) and holds(state, world, n.when))), None)


def request_lines(state: State, world: World, visit: Visit) -> tuple[str, ...]:
    """The lines a diagnosis visit says after its opening."""
    line = news_line(state, world, visit)
    return visit.request if line is None else (*visit.request, line)


def with_news_said(state: State, world: World) -> State:
    """`state` with the news of the visit now at the counter written down, when it is a candidate with a `when`."""
    visit = world.content.visit_by_id.get(counter(state, world) or "")
    if visit is None or not visit.news:
        return state
    chosen = next((n for n in visit.news if n.line == news_line(state, world, visit)), None)
    if chosen is None or chosen.when is None:
        return state
    kept = note_said(state, visit.id, chosen.line)
    return note_shown(kept, chosen.line) if keyed(chosen.when) and kept is not state else kept
