"""Where each remedy of a diagnosis visit's case comes from, for the case's foot once that remedy is picked and before the
commit (docs/decisions/counter.md, "The front room's ordinary customers")."""

from typing import Literal

from pydantic import BaseModel

from .... import engine
from ...line_views import LineView
from ..sources import NeedView, inputs_for
from .squeeze import squeeze_line


class RemedyFromView(BaseModel):
    """Where one remedy of a diagnosis visit's case comes from."""

    remedy: str
    """The case's remedy id: what `serve` names as `remedy`."""
    kind: Literal["shelf", "made"]
    """`shelf`: a jar from Ebba's shelf, for an ordinary customer (no stock is taken; serving takes `serve_hours`).
    `made`: the reply it leads to hands over a counter remedy, made from its recipe (`needs`)."""
    needs: list[NeedView]
    """With `made`: the recipe's inputs, each with what the shop lacks now; empty with `shelf`."""
    squeeze: LineView | None
    """With `made`, while another open promise needs an input of its recipe and fewer of it are held and come before the
    later due day than they need between them (`engine/supply/squeeze.py`): the foot's line saying so before the commit
    ("Wilf is waiting on camphor too, and only one comes before Tuesday 17 March."). None otherwise."""


def remedy_from(state: engine.State, world: engine.World, visit: engine.Visit) -> list[RemedyFromView]:
    """`remedy_from` for `visit`: keyed on the pool (`is_customer`) and each remedy's reply's `hands_over`."""
    case = world.cases.get(visit.case or "") if visit.kind == "diagnosis" else None
    if case is None:
        return []
    shelf = engine.is_customer(world, visit.id)
    out: list[RemedyFromView] = []
    for remedy, outcome in case.outcomes().items():
        reply = visit.on_outcome.get(outcome)
        if reply is not None and reply.hands_over is not None:
            line = squeeze_line(state, world, reply.hands_over, engine.due_of(state, world, visit), visit.id)
            out.append(RemedyFromView(remedy=remedy, kind="made", needs=inputs_for(state, world, reply.hands_over), squeeze=line))
        elif shelf:
            out.append(RemedyFromView(remedy=remedy, kind="shelf", needs=[], squeeze=None))
    return out
