"""What a diagnosis visit says at the counter after its opening: the request lines, then one news line. The news is the
first of the visit's candidates whose `when` holds now, a deterministic pick with no chance in it."""

from ..content import Visit
from ..passing.beat_state import holds
from ..state import State
from ..world import World


def news_line(state: State, world: World, visit: Visit) -> str | None:
    """The visit's news now, or None for a visit with no news."""
    return next((n.line for n in visit.news if holds(state, world, n.when)), None)


def request_lines(state: State, world: World, visit: Visit) -> tuple[str, ...]:
    """The lines a diagnosis visit says after its opening."""
    line = news_line(state, world, visit)
    return visit.request if line is None else (*visit.request, line)
