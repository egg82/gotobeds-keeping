"""What a visit says at the counter: its opening lines, then a diagnosis visit's request lines and one news line.

The news is chosen from the visit's candidates in order. A villager's own candidates (`Villager.news`) come before the visit's list. A candidate with a `when` is said at most once a save: it is
taken while its `when` holds and no visit has said it, and the visit then keeps it (written to `State.said` when the
visit comes to the counter, `with_news_said`, as `said.py` records). The last candidate has no `when` and repeats freely.
No chance is involved."""

from ..content import News, Visit
from ..passing.beat_state import holds
from ..state import State
from ..world import World
from .customers import family_key, has_come
from .order import counter
from .said import note_said, said_at, was_said


def candidates(world: World, visit: Visit) -> tuple[News, ...]:
    """The news a visit may say, in order: its villager's own candidates, then the visit's list; none for a visit with no
    news of its own."""
    if not visit.news:
        return ()
    speaker = next((v for v in world.content.villagers if v.id == visit.villager), None)
    return visit.news if speaker is None else (*speaker.news, *visit.news)


def news_line(state: State, world: World, visit: Visit) -> str | None:
    """The visit's news now, or None for a visit with no news."""
    options = candidates(world, visit)
    kept = said_at(state, visit.id)
    if kept is not None and any(n.line == kept for n in options):
        return kept
    return next((n.line for n in options if n.when is None or (not was_said(state, n.line) and holds(state, world, n.when))), None)


def opening_lines(state: State, world: World, visit: Visit) -> tuple[str, ...]:
    """The line ids of `visit`'s opening said now: each entry whose `when` holds (one with none always does), in data order,
    as a scene's own `when` gates the scene."""
    whens = visit.opening_when or (None,) * len(visit.opening)
    return tuple(x for x, when in zip(visit.opening, whens, strict=True) if holds(state, world, when))


def request_lines(state: State, world: World, visit: Visit) -> tuple[str, ...]:
    """The lines a diagnosis visit says after its opening. A customer whose case family has come before says its `again`
    line and then its `again_signs` line in place of the first two request lines, so the ask and the signs are never said
    twice and the grid can still be read."""
    line = news_line(state, world, visit)
    back = visit.again is not None and has_come(state, world, visit.id)
    signs = (visit.again_signs,) if visit.again_signs is not None else ()
    request = (visit.again, *signs, *visit.request[2:]) if back and visit.again is not None else visit.request
    return request if line is None else (*request, line)


def with_news_said(state: State, world: World) -> State:
    """`state` with the news of the visit now at the counter written down, when it is a candidate with a `when`, and the
    visit's case family written down when it has an `again` line (`family_key` and the visit's id, the first to arrive
    keeping it) (`customers.has_come`)."""
    visit = world.content.visit_by_id.get(counter(state, world) or "")
    state = _news_said(state, world)
    return state if visit is None or visit.again is None else note_said(state, family_key(world.content, visit.id), visit.id)


def _news_said(state: State, world: World) -> State:
    visit = world.content.visit_by_id.get(counter(state, world) or "")
    if visit is None:
        return state
    if not visit.news:
        return _opening_said(state, world, visit)
    line = news_line(state, world, visit)
    chosen = next((n for n in candidates(world, visit) if n.line == line), None)
    return state if chosen is None or chosen.when is None else note_said(state, visit.id, chosen.line)


def _opening_said(state: State, world: World, visit: Visit) -> State:
    """`state` with the opening's line written down when it is a news candidate of the visit's villager that has a `when`: an
    opening may carry a feast line, and the villager then says it no more as news."""
    speaker = next((v for v in world.content.villagers if v.id == visit.villager), None)
    once = {n.line for n in (() if speaker is None else speaker.news) if n.when is not None}
    line = next((x for x in visit.opening if x in once), None)
    return state if line is None else note_said(state, visit.id, line)
