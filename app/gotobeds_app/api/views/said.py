"""What a command makes someone say, and the line showing a visitor go, as the play routes return them. A payment of years
that crosses a band adds the shop's line for it (docs/decisions/workings.md, "Paying years shows on the body")."""

from ... import engine
from ..line_views import LineView, line_view
from .lots.cart import bought_line
from .exits import exit_of, fills, handed
from .ebba.list_line import list_lines_written


def said_lines(before: engine.State, after: engine.State, command: engine.Command,
               world: engine.World) -> tuple[list[LineView], str | None]:
    """What `_said` gives, then the line showing a visitor go when the command sees one out (`views/exits.py`), so a visit ends
    on its exit and the door, never on the empty counter (docs/decisions/counter.md, "Every visit ends with the visitor
    going")."""
    said, meets = _said(before, after, command, world)
    said = [*said, *bought_line(before, after, command, world), *_years_mark(before, after, world), *list_lines_written(before, after, command, world)]
    leaves = exit_of(before, after, command, world)
    return (said if leaves is None else [*said, line_view(world.content, leaves[0], after, leaves[1])]), meets


def _years_mark(before: engine.State, after: engine.State, world: engine.World) -> list[LineView]:
    """The shop's line for the band of years a command's payment crossed, if content has one: none when it crossed none."""
    band = engine.years_crossed(before, after, world)
    line = (world.content.years_marks or {}).get(band) if band is not None else None
    return [] if line is None else [line_view(world.content, line, after)]


def _written(before: engine.State, after: engine.State, visit: str) -> str | None:
    """The result `visit` got from the command that took `before` to `after`; None when the command wrote none, however
    many results an earlier episode of a recurring visit left."""
    return dict(after.results[len(before.results):]).get(visit)


def _said(before: engine.State, after: engine.State, command: engine.Command,
          world: engine.World) -> tuple[list[LineView], str | None]:
    """What a successful command makes someone say, and what it meets: the outcome reply of a `serve` that concludes
    the visit or of a `hand_over`, or of each remedy set aside that a `next` saw taken (`handed`), or of the diagnosis whose promised work a `thread`, `unthread`, `call_back` or `burn`
    did; a `daylight` says its pick's lines then the reply of the outcome it recorded, meeting what that reply meets; a `serve` that leaves
    the visit owed says its `promised` lines, meeting nothing yet; a `make` stopped by a kept input says its
    unchanged line (meeting nothing); a `choose` says its pick's lines, meeting nothing yet, or, for a pick that concludes
the visit, its pick's lines then its reply's, meeting what the reply meets; a `terms` says the patron's
    answer to what was asked, meeting nothing; any other says nothing."""
    if isinstance(command, engine.Thread | engine.Unthread | engine.CallBack | engine.Burn):
        entry = next(o for o in (*before.ledger, *engine.stayed(before, world)) if o.visit == command.visit)
        reply = next(v for v in world.content.visits if v.id == command.visit).on_outcome[entry.outcome or ""]
        return [line_view(world.content, reply.line, after)], reply.meets
    if isinstance(command, engine.Daylight):
        visit = next(v for v in world.content.visits if v.id == command.visit)
        pick = engine.daylight_pick(visit)
        assert pick is not None
        reply = visit.on_outcome[dict(after.results)[visit.id]]
        return [line_view(world.content, ln, after) for ln in (*pick.lines, reply.line)], reply.meets
    if isinstance(command, engine.Terms):
        term = engine.term_taken(after, world, command.visit)
        return ([line_view(world.content, term.line, after)] if term is not None else []), None
    if isinstance(command, engine.Choose):
        visit = next(v for v in world.content.visits if v.id == command.visit)
        pick = next(p for p in visit.picks if p.outcome == command.pick)
        reply = visit.on_outcome[pick.outcome]
        lines = (*pick.lines, reply.line) if reply.concludes else pick.lines
        return [line_view(world.content, ln, after) for ln in lines], reply.meets if reply.concludes else None
    if isinstance(command, engine.Make):
        recipe = next(r for r in world.content.recipes if r.id == command.recipe)
        line = recipe.unchanged if engine.stopped(world, recipe) else None
        return ([line_view(world.content, line, after)] if line is not None else []), None
    if isinstance(command, engine.Next):
        replies = [next(v for v in world.content.visits if v.id == o.visit).on_outcome[o.outcome or ""] for o in handed(before, after)]
        return [line_view(world.content, r.line, after) for r in replies], (replies[-1].meets if replies else None)
    if not isinstance(command, engine.Serve | engine.HandOver):
        return [], None
    visit = next(v for v in world.content.visits if v.id == command.visit)
    concluded = _written(before, after, visit.id)
    if concluded is not None:
        reply = visit.on_outcome[concluded]
        return [line_view(world.content, reply.line, after)], reply.meets
    owed = next((o for o in after.ledger if o.visit == visit.id and o.promised), None)
    promised = visit.on_outcome[owed.outcome].promised if owed is not None and owed.outcome is not None else ()
    return [line_view(world.content, x, after, fills(after, world, visit)) for x in promised], None
