"""A visitor's exit (docs/decisions/counter.md, "Every visit ends with the visitor going"): which line shows them go
when a command sees them out of the shop, by how their visit ended, and what fills its spans."""

from ... import engine
from ...engine.content.model import OWN_ONLY_KINDS
from ...engine.content.date_text import day_text


def ended(state: engine.State, visit: engine.Visit) -> str:
    """How `visit` ended, as a `leaves` key: a counter remedy owed, night work owed, or left open on the ledger, else
    by its last result: `missed` for a reply that does not meet the real problem when the visit authors that exit."""
    opened = next((o for o in state.ledger if o.visit == visit.id), None)
    if opened is not None:
        return "owed" if opened.owes is not None else "promised" if opened.promised else "left"
    result = next((r for b, r in reversed(state.results) if b == visit.id), "left")
    reply = visit.on_outcome.get(result)
    if reply is None:
        return result
    return "missed" if not reply.met and "missed" in visit.leaves else "served"


def _went(state: engine.State, visit: engine.Visit) -> bool:
    """The visit concluded on a reply whose own line shows the visitor go (`Reply.goes`): no exit follows it."""
    result = next((r for b, r in reversed(state.results) if b == visit.id), None)
    reply = None if result is None else visit.on_outcome.get(result)
    return reply is not None and reply.goes


def exit_line(world: engine.World, visit: engine.Visit, kind: str) -> str | None:
    """The visit's own exit for ending `kind`, else one of the shared ones for it (the content's `exits`), picked by the
    visit's place in the content so the same visit always says the same one."""
    own = visit.leaves.get(kind)
    shared = (world.content.exits or {}).get(kind, ())
    if own is not None or not shared:
        return own
    return shared[next(i for i, v in enumerate(world.content.visits) if v.id == visit.id) % len(shared)]


def fills(state: engine.State, world: engine.World, visit: engine.Visit, said_in: engine.State | None = None) -> dict[str, str]:
    """What an exit's spans are filled with: the name the visitor is called, the day their commission falls due, as the
    ledger names it ("Saturday 14 February"), and the remedy it owes. The date is worded from the day of `said_in`, the
    state whose slot the exit is said in, when it is not `state`'s own."""
    today = said_in or state
    out = {"visitor": engine.called_name(world.content, visit.villager)}
    opened = next((o for o in state.ledger if o.visit == visit.id), None)
    if opened is not None:
        out["due"] = day_text(engine.day_facts(today, world, opened.due), engine.years_ahead(today, world, opened.due))
        out["remedy"] = next((r.name.lower() for r in world.content.remedies if r.id == opened.owes), "")
    return out


def handed(before: engine.State, after: engine.State) -> list[engine.Open]:
    """The commissions `before` had a remedy set aside for that are gone from the ledger in `after`: handed over as a
    beat of their villager's went (`engine/counter/aside.py`)."""
    left = {o.visit for o in after.ledger}
    return [o for o in before.ledger if o.set_aside and o.visit not in left]


def _last_chance_exit(before: engine.State, world: engine.World, scene: engine.Scene) -> tuple[str, dict[str, str]] | None:
    """A scene with no exit of its own, let go while its villager's commission falls due today with nothing set aside: that
    commission's `left` exit, the visitor going without it (`OwingView.last_chance`)."""
    visits = world.content.visit_by_id
    entry = next((o for o in before.ledger if o.owes is not None and not o.set_aside and o.due <= before.day
                  and visits[o.visit].villager in scene.cast), None)
    line = None if entry is None else exit_line(world, visits[entry.visit], "left")
    return None if entry is None or line is None else (line, fills(before, world, visits[entry.visit]))


def exit_of(before: engine.State, after: engine.State, command: engine.Command,
          world: engine.World) -> tuple[str, dict[str, str]] | None:
    """The line showing a visitor go and its fills, when `command` sees one out: the one handed a remedy (they came in
    for it, or called back for the one set aside for them as a `next` let their beat go), else the beat at the counter
    once the command has taken it off (by how its visit ended, or its scene's)."""
    took = handed(before, after) if isinstance(command, engine.Next) else []
    given = took[-1].visit if took else command.visit if isinstance(command, engine.HandOver) else None
    if given is not None:
        visit = next(v for v in world.content.visits if v.id == given)
        line = exit_line(world, visit, "served")
        return None if line is None else (line, fills(after, world, visit))
    here = engine.counter(before, world)
    moved = (after.day, after.slot) != (before.day, before.slot)
    if here is None or (engine.counter(after, world) == here and not moved):
        return None
    scene = next((s for s in world.content.scenes if s.id == here), None)
    if scene is not None:
        return _last_chance_exit(before, world, scene) if scene.leaves is None else (scene.leaves, {})
    visit = next(v for v in world.content.visits if v.id == here)
    if _went(after, visit):
        return None
    kind = ended(after, visit)
    line = visit.leaves.get(kind) if kind in OWN_ONLY_KINDS else exit_line(world, visit, kind)
    return None if line is None else (line, fills(after, world, visit, before))
