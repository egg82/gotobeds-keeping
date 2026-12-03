"""The grimoire as the play routes show it (docs/systems.md, "Grimoire"): a page for each ingredient the shopkeeper
knows anything about and each villager met, with the entries written on it, and Ebba's notes (`ways.py`) with her list
(`blank_list.py`). Built from `State.learned` and
`State.used`; the server decides what is written, the page only lays it out."""

from typing import Literal

from pydantic import BaseModel

from ... import engine
from ..counter_views import PageView
from ..day_views import DayView, day_view
from .blank_list import BlankListView, blank_list_view
from .case_record import CaseRecordView, Named, case_record
from .items import IngredientView, PersonView, person
from .ways import WayPageView, ways_view


class TagView(BaseModel):
    id: str
    name: str


class EntryView(BaseModel):
    """One entry on a page. Nothing on it changes once written; a later entry can only cross it out (`closed_by`)."""

    id: str
    hand: Literal["mine", "ebba"]
    """Whose writing it is: the shopkeeper's, or Ebba's in the margin."""
    kind: Literal["fact", "guess", "gap"]
    """"gap": an open question, shown as one until an entry answers it."""
    text: str
    written: DayView | None
    """The day it was written; None for an entry on the page from the start."""
    who: PersonView | None
    """Whose visit or scene, whose trust, or which patron's paid secret wrote it; None when it was on the page from the start, or learned by using an
    ingredient or making a recipe."""
    closed_by: str | None
    """The id of a written entry on this page that crosses this guess out or answers this gap; None while it stands."""
    record: CaseRecordView | None
    """On a villager's page, a diagnosis's record: what it came to, `text` being what was asked; None on any other
    entry."""


class IngredientPageView(BaseModel):
    ingredient: IngredientView
    tags: list[TagView] | None
    """Its tags, in data order; None while the shopkeeper does not know them (shown as unknown, never guessed)."""
    tags_learned: DayView | None
    """The day making something first used it up, when that is how its tags became known; else None."""
    entries: list[EntryView]
    """Entries on the page from the start, in data order, then written ones in the order written."""


class CustomerPageView(BaseModel):
    villager: PersonView
    book: PageView | None
    """Their page in the account book, when content has one."""
    entries: list[EntryView]
    """As an ingredient page's."""


class GrimoireView(BaseModel):
    ingredients: list[IngredientPageView]
    """Every ingredient whose tags are known or that has an entry written, by name."""
    customers: list[CustomerPageView]
    """Every villager the save has met, and the shop's keeper from the start, by name."""
    ways: list[WayPageView]
    """Ebba's notes: a page per patron's way back to her, for each patron met or with a piece written (`ways.py`)."""
    blank_list: BlankListView | None
    """Her list headed "if nobody minded", among the notes once they show or once a name is written (`blank_list.py`)."""
    forgot_ebba: bool
    """The shopkeeper has forgotten Ebba (an ending's scene wrote it): the notes are named as nobody's they remember."""


def _who(world: engine.World, learned: engine.Learned | None) -> PersonView | None:
    if isinstance(learned, engine.Concluded):
        visit = next((v for v in world.content.visits if v.id == learned.visit), None)
        return None if visit is None else person(world.content, visit.villager)
    if isinstance(learned, engine.Paid):
        teller = next((v.villager for v in world.content.visits for r in v.on_outcome.values() for t in r.terms
                       if t.id == learned.term), None)
        return None if teller is None else person(world.content, teller)
    if isinstance(learned, engine.Met):
        return person(world.content, learned.villager)
    if not isinstance(learned, (engine.When, engine.Shown)):
        return None
    if isinstance(learned, engine.When) and learned.trust is not None:
        return person(world.content, learned.trust)
    visit = next((v for v in world.content.visits if v.id == learned.beat), None)
    if visit is not None:
        return person(world.content, visit.villager)
    scene = next((s for s in world.content.scenes if s.id == learned.beat), None)
    return person(world.content, scene.cast[0]) if scene is not None and scene.cast else None


def _entries(state: engine.State, world: engine.World, about: tuple[str, str], named: Named) -> list[EntryView]:
    days = dict(state.learned)
    mine = [e for e in world.content.grimoire.entries if e.about == about]
    shown = [e for e in mine if e.learned is None] + sorted(
        (e for e in mine if e.id in days), key=lambda e: [x for x, _ in state.learned].index(e.id))
    closer = {e.closes: e.id for e in shown if e.closes is not None}
    return [EntryView(id=e.id, hand="mine" if e.hand == "mine" else "ebba",
                      kind="fact" if e.kind == "fact" else "guess" if e.kind == "guess" else "gap", text=e.text,
                      written=day_view(engine.day_facts(state, world, days[e.id])) if e.id in days else None,
                      who=_who(world, e.learned), closed_by=closer.get(e.id),
                      record=case_record(state, world, named, e)) for e in shown]


def _ingredient(state: engine.State, world: engine.World, x: engine.Ingredient, named: Named) -> IngredientPageView:
    names = {t.id: t.name for t in world.content.grimoire.tags}
    known = engine.tags_known(state, world, x)
    used = dict(state.used)
    learned = day_view(engine.day_facts(state, world, used[x.id])) if known and x.id in used and not \
        any(s.kind == "herb_bed" for s in x.supplies) else None
    return IngredientPageView(
        ingredient=IngredientView(id=x.id, name=x.name, icon=x.icon),
        tags=[TagView(id=t, name=names.get(t, t)) for t in x.tags] if known else None, tags_learned=learned,
        entries=_entries(state, world, ("ingredient", x.id), named))


def _customer(state: engine.State, world: engine.World, villager: str, named: Named) -> CustomerPageView:
    page = next((p for p in world.content.book.pages if p.villager == villager), None)
    book = None if page is None else PageView(villager=person(world.content, villager), trades=page.trades, ebba=list(page.ebba))
    return CustomerPageView(villager=person(world.content, villager), book=book,
                            entries=_entries(state, world, ("villager", villager), named))


def grimoire_view(state: engine.State, world: engine.World, named: Named) -> GrimoireView:
    pages = [_ingredient(state, world, x, named) for x in world.content.ingredients]
    met = engine.met(state, world.content)
    customers = [_customer(state, world, v.id, named) for v in world.content.villagers if v.id in met or v.role == "keeper"]
    ways = ways_view(state, world)
    return GrimoireView(
        ingredients=sorted((p for p in pages if p.tags is not None or p.entries), key=lambda p: p.ingredient.name),
        customers=sorted(customers, key=lambda p: p.villager.name), ways=ways,
        blank_list=blank_list_view(state, world, bool(ways)), forgot_ebba=state.forgot_ebba)
