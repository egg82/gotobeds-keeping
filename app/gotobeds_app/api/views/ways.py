"""Ebba's notes as the grimoire shows them (docs/systems/engine.md, "Patrons"; docs/decisions/trust.md, "A way's page shows
when it can no longer be finished"): a page per patron's way back to Ebba, filling as they are served, with whether it
can still be finished. The server decides all of it (`engine.reach`); the page only lays it out."""

from typing import Literal

from pydantic import BaseModel

from ... import engine
from ..day_views import DayView, day_at
from .items import PersonView, person


class PieceView(BaseModel):
    """One piece of a way's page: Ebba's own, on it from the start, or one the shopkeeper writes in."""

    id: str
    hand: Literal["mine", "ebba"]
    text: str | None
    """None while it is not written: a blank line, its words never sent ahead."""
    written: DayView | None
    """The day it was written; None for Ebba's own and for one not written yet."""
    finishes: bool
    """Writing it finishes the way."""


class ReachView(BaseModel):
    """Whether the way can still be finished. Every value comes true: "closed" is never shown while it could be."""

    status: Literal["finished", "open", "last_chance", "closed"]
    """"last_chance": it can be finished only if `who`'s visit, which the calendar shows, is served by `by`.
    "open": it can be finished and no visit the calendar shows decides it yet."""
    who: PersonView | None
    """Whose visit is the last chance; None unless `status` is "last_chance"."""
    by: DayView | None
    """The last day on which serving that visit still keeps the way open; None unless `status` is "last_chance"."""
    slot: Literal["morning", "afternoon", "night"] | None
    """The last slot of `by` in which serving it still keeps the way open; None when the whole day does, and unless
    `status` is "last_chance"."""


class WayPageView(BaseModel):
    patron: PersonView
    pieces: list[PieceView]
    """In the page's order: Ebba's own and every piece, written or not."""
    written: int
    """Pieces the shopkeeper has written in."""
    total: int
    """Pieces to write in all; Ebba's own count in neither."""
    reach: ReachView | None
    """None while content has no piece that finishes this way: unknown, never guessed."""


def _reach(state: engine.State, world: engine.World, r: engine.Reach | None) -> ReachView | None:
    if r is None:
        return None
    if r.finished or not r.open or r.risk is None or r.by is None:
        status: Literal["finished", "open", "closed"] = "finished" if r.finished else "open" if r.open else "closed"
        return ReachView(status=status, who=None, by=None, slot=None)
    visit = next(v for v in world.content.visits if v.id == r.risk)
    return ReachView(status="last_chance", who=person(world.content, visit.villager), by=day_at(state, world, r.by),
                     slot=None if r.slot is None else r.slot.value)


def _page(state: engine.State, world: engine.World, patron: str) -> WayPageView:
    days = dict(state.learned)
    pieces = [PieceView(id=e.id, hand="ebba" if e.hand == "ebba" else "mine",
                        text=e.text if e.learned is None or e.id in days else None,
                        written=day_at(state, world, days[e.id]) if e.id in days else None, finishes=e.finishes)
              for e in engine.pieces(world, patron) if not e.counts_when_learned or e.id in days]
    written, total = engine.progress(state, world, patron)
    return WayPageView(patron=person(world.content, patron), pieces=pieces, written=written, total=total,
                       reach=_reach(state, world, engine.reach(state, world, patron)))


def ways_view(state: engine.State, world: engine.World) -> list[WayPageView]:
    """A page for each patron the save has met or has written a piece for, in content order."""
    met = engine.met(state)
    days = dict(state.learned)
    shown = [p for p in engine.way_patrons(world)
             if p in met or any(e.id in days for e in engine.pieces(world, p))]
    return [_page(state, world, p) for p in shown]
