"""A patron's terms for night work as the play routes show them: what each may be asked for, and what it brings in."""

from dataclasses import replace
from typing import Literal

from pydantic import BaseModel

from ... import engine
from .items import HoldingView, holding_view


class TermView(BaseModel):
    """One thing the shopkeeper may ask for the work, paid when the work is done; a job that lapses pays nothing."""

    term: str
    """What a `terms` command names as `term`."""
    kind: Literal["rarity", "secret", "nothing"]
    name: str
    """What the choice says."""
    brings: list[HoldingView]
    """A rarity's ingredients, each with what the shop holds now and once it is paid; empty for any other kind."""
    page: str | None
    """A secret's grimoire page: the name of the ingredient or villager it is written about (an ingredient's tags are
    known once it is written); None for any other kind."""


def _page(world: engine.World, term: engine.Term) -> str | None:
    entry = next((e for e in world.content.grimoire.entries
                  if isinstance(e.learned, engine.Paid) and e.learned.term == term.id), None)
    if term.kind != "secret" or entry is None:
        return None
    kind, ref = entry.about
    pages = world.content.ingredients if kind == "ingredient" else world.content.villagers
    return next(p.name for p in pages if p.id == ref)


def term_view(state: engine.State, world: engine.World, term: engine.Term) -> TermView:
    kind: Literal["rarity", "secret", "nothing"] = (
        "rarity" if term.kind == "rarity" else "secret" if term.kind == "secret" else "nothing")
    stock = dict(state.stock)
    for item, count in term.brings:
        stock[item] = stock.get(item, 0) + count
    paid = replace(state, stock=tuple(sorted(stock.items())))
    return TermView(term=term.id, kind=kind, name=term.name,
                    brings=[holding_view(state, paid, world, x, "ingredient") for x, _ in term.brings],
                    page=_page(world, term))


def offered_terms(state: engine.State, world: engine.World, visit: str) -> list[TermView] | None:
    """The terms `visit` may be asked for now, in data order; None while it is not asking terms."""
    entry = engine.asking_terms(state, visit)
    return None if entry is None else [term_view(state, world, t) for t in engine.terms_offered(state, world, entry)]


def taken_term(state: engine.State, world: engine.World, visit: str) -> TermView | None:
    """The term `visit`'s night job was taken on, still to be paid while the work is owed; None when none was."""
    term = engine.term_taken(state, world, visit)
    return None if term is None else term_view(state, world, term)
