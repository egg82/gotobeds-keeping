"""What a visit says at the counter: its opening lines, then a diagnosis visit's request lines and one news line.

The news is chosen from the visit's candidates in order. A villager's own candidates (`Villager.news`) keep their own order, up to and including the last one tagged `premise` (or none of them, when there is no such line); the visit's entries tagged `first` follow, then the rest of the villager's own candidates, then the rest of the visit's list, then those of the villager's tagged `filler`. Every candidate is said at most once a save, the last (no `when`) included: it is
taken while its `when` holds and no visit has said it, and the visit then keeps it for the current stay (written to `State.said` when the
visit comes to the counter, `with_news_said`, as `said.py` records). A visit with no unsaid candidate says no news.
A return's `again` and `again_signs` lines are picked the same way, first unsaid wins, and written when it arrives.
No chance is involved."""

from ..content import News, Visit, When
from ..content.model import FIRST, PREMISE
from ..passing.beat_state import holds
from ..state import State
from ..world import World
from .customers import family_key, has_come
from .order import counter
from .said import note_said, note_said_in_stay, said_at, said_in_stay, was_said

FILLER = "filler"


def candidates(world: World, visit: Visit) -> tuple[News, ...]:
    """The news a visit may say, in order: the villager's own candidates (not `filler`) up to and including their last
    `premise` line (none of them when there is none), the visit's own `first` entries, the rest of the villager's own
    candidates, the rest of the visit's list, then the villager's `filler` candidates; none for a visit with no news of
    its own."""
    if not visit.news:
        return ()
    first, rest = [n for n in visit.news if n.tag == FIRST], [n for n in visit.news if n.tag != FIRST]
    speaker = next((v for v in world.content.villagers if v.id == visit.villager), None)
    own: tuple[News, ...] = () if speaker is None else speaker.news
    plain = [n for n in own if n.tag != FILLER]
    held = max((i + 1 for i, n in enumerate(plain) if n.tag == PREMISE), default=0)
    return (*plain[:held], *first, *plain[held:], *rest, *(n for n in own if n.tag == FILLER))


def news_line(state: State, world: World, visit: Visit) -> str | None:
    """The visit's news now: the line it said this stay, else the first unsaid candidate that holds; None for a visit with no news
    or none left unsaid. On its pinned day a visit passes over a line on `first_case`, which waits for the villager's next
    ordinary visit."""
    options = candidates(world, visit)
    kept = said_in_stay(state, visit.id)
    if kept is not None and any(n.line == kept for n in options):
        return kept
    pool = world.content.customers
    if pool is not None and pool.pinned.get(state.day) == visit.id:
        options = tuple(n for n in options if n.when is None or all(c.first_case is None for c in n.when.conditions))
    return next((n.line for n in options if not was_said(state, n.line) and (n.when is None or holds(state, world, n.when))), None)


def _gated(state: State, world: World, ids: tuple[str, ...], whens: tuple[When | None, ...],
           before: tuple[tuple[int, ...], ...]) -> tuple[str, ...]:
    """The lines of `ids` said now, in data order: each whose `when` holds (one with none always does) while no earlier
    member of its variant group's does, as `passing/beat_state.py` `comes` gates a scene."""
    held = [holds(state, world, w) for w in (whens or (None,) * len(ids))]
    return tuple(x for j, x in enumerate(ids) if held[j] and not any(held[k] for k in (before[j] if before else ())))


def opening_lines(state: State, world: World, visit: Visit) -> tuple[str, ...]:
    """The line ids of `visit`'s opening said now (`_gated`)."""
    return _gated(state, world, visit.opening, visit.opening_when, visit.opening_before)


def request_lines(state: State, world: World, visit: Visit) -> tuple[str, ...]:
    """The lines a diagnosis visit says after its opening. A customer whose case family has come before says an `again`
    line and then an `again_signs` line in place of the first two request lines, so the ask and the signs are never said
    twice and the grid can still be read. A request line is said as an opening line is (`_gated`)."""
    line = news_line(state, world, visit)
    back = bool(visit.again) and has_come(state, world, visit.id)
    said = _gated(state, world, visit.request, visit.request_when, visit.request_before)
    signs = (_return_line(state, visit, AGAIN_SIGNS, visit.again_signs),) if visit.again_signs else ()
    request = (_return_line(state, visit, AGAIN, visit.again), *signs, *said[2:]) if back else said
    return request if line is None else (*request, line)


AGAIN, AGAIN_SIGNS = "again", "again_signs"


def _return_key(field: str, visit: Visit) -> str:
    """Where `State.said` keeps the return line of that field a visit said."""
    return f"{field}:{visit.id}"


def _return_line(state: State, visit: Visit, field: str, options: tuple[str, ...]) -> str:
    """The visit's return line of `field`: the one it already said, else the first of `options` not yet said in the save,
    else the first, since a return still has to say its ask."""
    kept = said_at(state, _return_key(field, visit))
    if kept in options:
        return kept
    return next((x for x in options if not was_said(state, x)), options[0])


def with_news_said(state: State, world: World) -> State:
    """`state` with the news of the visit now at the counter written down; the visit's case family written down when it
    has an `again` line (`family_key` and the visit's id, the first to arrive keeping it; `customers.has_come`); and, for
    a return, the `again` and `again_signs` lines it says."""
    visit = world.content.visit_by_id.get(counter(state, world) or "")
    state = _news_said(state, world)
    if visit is None or not visit.again:
        return state
    if has_come(state, world, visit.id):
        state = note_said(state, _return_key(AGAIN, visit), _return_line(state, visit, AGAIN, visit.again))
        if visit.again_signs:
            state = note_said(state, _return_key(AGAIN_SIGNS, visit), _return_line(state, visit, AGAIN_SIGNS, visit.again_signs))
    return note_said(state, family_key(world.content, visit.id), visit.id)


def _news_said(state: State, world: World) -> State:
    visit = world.content.visit_by_id.get(counter(state, world) or "")
    if visit is None:
        return state
    if not visit.news:
        return _opening_said(state, world, visit)
    line = news_line(state, world, visit)
    chosen = next((n for n in candidates(world, visit) if n.line == line), None)
    return state if chosen is None else note_said_in_stay(state, visit.id, chosen.line)


def _opening_said(state: State, world: World, visit: Visit) -> State:
    """`state` with the opening's line written down when it is a news candidate of the visit's villager that has a `when`: an
    opening may carry a feast line, and the villager then says it no more as news."""
    speaker = next((v for v in world.content.villagers if v.id == visit.villager), None)
    once = {n.line for n in (() if speaker is None else speaker.news) if n.when is not None}
    line = next((x for x in visit.opening if x in once), None)
    return state if line is None else note_said(state, visit.id, line)
