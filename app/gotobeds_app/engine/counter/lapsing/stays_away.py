"""Someone let down keeps away (docs/decisions/counter.md, "The front room's ordinary customers"): a villager whose
patron promise was broken, let go or lapsed, is not drawn as an ordinary customer from the day after the break until the scene that answers it has gone. A patron promise is a non-pool visit's reply that owes
work; an ordinary customer's own promise echoes through the pool instead (`pool_echo.py`). Their placed scenes and pinned
visits still come: only the draw (`counter/customers.py`) reads the windows.

A window is (visit, first day barred, last day barred), the last 0 while the answer is yet to go, written when the
promise breaks (`note_break`) and when its answer goes (`note_answer`). Both days are kept, since nothing else records
the day a non-pool promise broke, and a draw worked out after either must give the days already played the customers
they had. A break on entering a day bars that day (nobody has come yet), one let go mid-day bars from the next.

An answer is a scene whose `when` reads that visit as `lapsed` (or its `beat` as `none`) and that is an echo or has the
visit's villager in its cast: read from the fields, so `answering` lists them for the content check
(`content/customers/stays_away.py`) and for `note_answer`."""

from ...content import Content, Visit, read_when
from ...passing.kept import Kept
from ...state import Open, State, replace
from ...world import World

NEVER = 10**6
"""The last day of a window whose answer is yet to go."""

_answers = Kept[None, dict[str, frozenset[str]]]()


def is_patron_promise(world: World, visit: Visit, entry: Open) -> bool:
    """`entry`, a commission of `visit` on the ledger, owes work and is not an ordinary customer's."""
    pool = world.content.customers
    return entry.promised and (pool is None or visit.id not in pool.visits)


def answering(content: Content) -> dict[str, frozenset[str]]:
    """Each scene that answers the breaking of a promise, with the visits whose broken promise it answers."""
    kept = _answers.of(content)
    if None not in kept:
        out = dict[str, set[str]]()
        for v in (v for v in content.visits if any(r.owes_work for r in v.on_outcome.values())):
            owing = {o for o, r in v.on_outcome.items() if r.owes_work}
            for s in content.scenes:
                when = read_when(content, s)
                if when is None or not (s.echo or v.villager in s.cast) or any(c.on_ending for c in when.conditions):
                    continue
                if any((c.lapsed and v.id in c.lapsed and owing & set(c.states))
                       or (c.beat == v.id and set(c.states) <= {"none"}) for c in when.conditions):
                    out.setdefault(s.id, set()).add(v.id)
        kept[None] = {s: frozenset(vs) for s, vs in out.items()}
    return kept[None]


def note_break(state: State, world: World, visit: Visit, entry: Open) -> State:
    """`state` with the broken promise of `entry` written as a window, when it is a patron's."""
    if not is_patron_promise(world, visit, entry):
        return state
    first = state.day + (1 if entry.due >= state.day else 0)
    return replace(state, stays_away=(*state.stays_away, (visit.id, first, 0)))


def note_answer(state: State, world: World, scene: str) -> State:
    """`state` with the windows `scene` answers closed on today; unchanged once an ending is fixed, since today stays barred
    either way and no ordinary customer comes on a later day."""
    mine = answering(world.content).get(scene)
    if not mine or not state.stays_away or state.ending is not None:
        return state
    return replace(state, stays_away=tuple((v, f, state.day if v in mine and not last else last)
                                           for v, f, last in state.stays_away))


def barred(state: State, world: World) -> frozenset[tuple[str, int, int]]:
    """(villager, first day, last day) of each window, the last `NEVER` while its answer is yet to go."""
    by_id = world.content.visit_by_id
    return frozenset((by_id[v].villager, f, last or NEVER) for v, f, last in state.stays_away)

