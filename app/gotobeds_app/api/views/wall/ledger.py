"""The ledger on the wall as the play routes show it: each open commission, built from the engine's values and the
world's content."""

from typing import Literal

from pydantic import BaseModel

from .... import engine
from ....engine.supply.finish import book_return, finish_refusal
from ...counter_views import accepted
from ...day_views import DayView, day_at
from ..items import CounterRemedyView, PersonView, person
from ..sources import NeedView, inputs_for
from .carts import CartDayView, MoveView, NoCartView, missed_cart, move_offer, next_cart, no_cart
from .squeeze import SqueezeView, squeeze_view
from ..terms import TermView, offered_terms, taken_term
from .let_go import LetGoView, let_go_view
from .promised import PromiseView, promise_view


class CallBackView(BaseModel):
    """The front-room slot a villager calls back in."""

    day: DayView
    slot: Literal["morning", "afternoon"]


class LedgerView(BaseModel):
    """An open commission: a diagnosis visit left unserved, or diagnosed and owed its remedy, until the end of `due`. None
    is listed once an ending is fixed."""

    visit: str
    villager: PersonView
    due: DayView
    """The last day it may be served or handed over, with that day's date fields."""
    owes: CounterRemedyView | None
    """The remedy promised at its diagnosis, still to be handed over; None otherwise."""
    works: str | None
    """The ring promised a threading at its diagnosis (a `wall` ring id), done by `thread` at night; None otherwise."""
    releases: str | None
    """The releasing promised at its diagnosis (an unthreading case id), done by `unthread` at night; None otherwise."""
    calls: str | None
    """The calling back promised at its diagnosis (a calling case id), done by `call_back` at night; None otherwise."""
    promise: PromiseView | None
    """What the commission promised, in the words the card, the letting-go sheet and the day's-end and wait lists share;
    None when nothing was promised."""
    left_with_you: str | None
    """With `calls` set: what the patron left with the shop for it, with its article ("the mare's browband"), from the reply
    that promised it; None otherwise."""
    forgets: str | None
    """The forgetting promised at its diagnosis (a forgetting case id), done by `burn` at night; None otherwise. With
    `owes`, `works`, `releases` and `calls` also None, the commission is undiagnosed (servable)."""
    set_aside: bool
    """One of `owes` is set aside for it: its villager calls back for it at `calls_back`, and it no longer lapses."""
    needs: list[NeedView]
    """While `owes` is owed with none set aside and none on the shelf: every input of the recipe that makes it, each with
    what the shop lacks (`short`) and where it comes from. The note says what is missing, as the mortar's card does, or
    what it uses when nothing is. Empty otherwise."""
    asidable: bool
    """A `set_aside` command naming `visit` would be accepted now: it is owed, none is set aside, and the shelf holds one."""
    move: MoveView | None
    """While `owes` is owed with none set aside and another open promise for the same remedy holds one: moving it here
    (`move_aside`) would be accepted; the note offers it, naming that villager. None otherwise."""
    cart_next: CartDayView | None
    """While `needs` is listed (nothing set aside, none on the shelf) and a cart lot brings an input the shop lacks before
    the promise is due: the soonest cart day that does, with the note's line ("Needs mustard seed · Josiah's cart,
    Friday"). None otherwise."""
    no_cart: list[NoCartView]
    """While `needs` is listed: each input the shop lacks whose first source is the cart, when no cart is left to bring it
    before the promise is due, with the line the note says in place of the cart's days ("No cart brings camphor before
    this falls due."). Empty otherwise."""
    cart_missed: CartDayView | None
    """On a pool promise that lapses (`lapsing`, the End sheet's lapses): the last cart day inside its window that carried an
    input the shop lacked, with the note's line ("Josiah's cart had mustard seed on Friday."). When that cart's lot was
    bought and went into another promise's make (`State.made_for`), the line says so: "..., and the camphor went into Wilf's
    ointment." None otherwise."""
    squeeze: SqueezeView | None
    """While `needs` is listed and another open promise needs an input of the recipe, with fewer of it held and coming
    before the later due day than they need between them (`engine/supply/squeeze.py`): that input and the first such
    promise's villager, whose line ends the note's line for it ("· Wilf needs it too"). None otherwise."""
    calls_back: CallBackView | None
    """When its villager calls back for the remedy set aside (`engine.calls_back`, the slot the engine places their
    return in); None unless `set_aside`."""
    terms: list[TermView]
    """What may still be asked for its night work, each taken by a `terms` command, when it was promised from the wall:
    empty unless its terms are being asked (until the slot ends), and while its visit is at the counter, which offers
    them (`CounterView.terms`)."""
    taken: TermView | None
    """The term asked for its night work, paid when the work is done; None when none was asked."""
    declinable: bool
    """A `decline` command naming `visit` would be accepted now: it is not yet diagnosed or promised."""
    let_go: LetGoView | None
    """What a `let_it_go` command naming `visit` would do, when it would be accepted and work was promised on it (a commission
    not yet promised is turned down: `declinable`); None otherwise."""
    no_counter_time: bool
    """It is not yet diagnosed, a remedy one of its outcomes owes is not on the shelf, and no counter slot is left before
    it falls due: a `serve` owing that remedy is refused `no_counter_time`, and the page says so on its note."""
    book_away: DayView | None
    """It is not yet diagnosed, and the county has the recipe book on every day with counter hours before it falls due, with
    no outcome's remedy known by heart: a `serve` owing it is refused `book_away`, and the note says the day the book
    comes back. None when `no_counter_time` is set or nothing refuses."""
    not_known_in_time: bool
    """It is not yet diagnosed, every remedy its outcomes owe that is not on the shelf is refused, and one of them because
    its recipe is not known in any counter slot left before it falls due: a `serve` owing it is refused
    `not_known_in_time`, and the page says so on its note. `no_counter_time` and `book_away` are then unset."""


def ledger_entry(state: engine.State, world: engine.World, visit_id: str, due: int, lapsing: bool = False) -> LedgerView:
    """The commission for `visit_id` due on `due`, with what `state` owes it, if anything."""
    visit = next(v for v in world.content.visits if v.id == visit_id)
    owed = engine.owed(state, visit_id)
    owes = None
    if owed is not None and owed.owes is not None:
        owes = CounterRemedyView(id=owed.owes, name=next(r.name for r in world.content.remedies if r.id == owed.owes))
    entry = next((o for o in state.ledger if o.visit == visit_id), None)
    works, releases, calls, forgets = ((None, None, None, None) if entry is None
                                       else (entry.works, entry.releases, entry.calls, entry.forgets))
    aside = entry is not None and entry.set_aside
    back = engine.calls_back(state, world, visit_id) if aside else None
    short = owes is not None and not aside and state.held(owes.id) == 0
    short_of_time = _short_of_time(state, world, visit, entry, due) if entry is not None else (False, None, False)
    return LedgerView(visit=visit_id, villager=person(world.content, visit.villager), due=day_at(state, world, due),
                      owes=owes, works=works, releases=releases, calls=calls, forgets=forgets,
                      promise=None if entry is None else promise_view(world, entry),
                      left_with_you=next((r.left_with_you for r in visit.on_outcome.values() if calls is not None and r.calls == calls), None),
                      set_aside=aside, needs=inputs_for(state, world, owes.id) if owes is not None and short else [],
                      asidable=owes is not None and accepted(state, engine.SetAside(visit_id), world),
                      move=move_offer(state, world, visit_id),
                      cart_next=next_cart(state, world, owes.id, due) if owes is not None and short else None,
                      no_cart=no_cart(state, world, owes.id, due) if owes is not None and short else [],
                      cart_missed=missed_cart(state, world, visit_id, owes.id, due) if owes is not None and short and lapsing else None,
                      squeeze=squeeze_view(state, world, owes.id, due, visit_id) if owes is not None and short else None,
                      calls_back=None if back is None else CallBackView(day=day_at(state, world, back[0]),
                                                                        slot="morning" if back[1] is engine.Slot.MORNING else "afternoon"),
                      terms=(offered_terms(state, world, visit_id) or []) if engine.counter(state, world) != visit_id else [],
                      taken=taken_term(state, world, visit_id),
                      declinable=accepted(state, engine.Decline(visit_id), world),
                      let_go=let_go_view(state, world, visit_id, promised_only=True),
                      no_counter_time=short_of_time[0], book_away=short_of_time[1], not_known_in_time=short_of_time[2])


def _refusals(state: engine.State, world: engine.World, visit: engine.Visit, entry: engine.Open, due: int) -> list[str | None]:
    """Why the finish of each remedy the shop lacks is refused (`finish_refusal`), None where it is not; empty when the shop
    holds all of them. The remedies are those a `serve` of the undiagnosed `visit` may owe, or the one a promise owes."""
    wanted = [None if entry.set_aside else entry.owes] if entry.promised else [r.hands_over for r in visit.on_outcome.values()]
    return [finish_refusal(state, world, due, x) for x in wanted if x is not None and state.held(x) == 0]


def _short_of_time(state: engine.State, world: engine.World, visit: engine.Visit, entry: engine.Open,
                   due: int) -> tuple[bool, DayView | None, bool]:
    """(`no_counter_time`, `book_away`, `not_known_in_time`) for a note: every owed remedy is refused, for the book when
    all of them are (it comes back on the returned day), else for not being known in time when one of them is, else for
    the hours. A promise says only the book (docs/decisions/marsh.md, "The Assessor reads the chalk")."""
    reasons = _refusals(state, world, visit, entry, due)
    if not reasons or None in reasons:
        return False, None, False
    back = book_return(state, world, due) if all(r == "book_away" for r in reasons) else None
    if back is not None:
        return False, day_at(state, world, back), False
    unknown = "not_known_in_time" in reasons and not entry.promised
    return not unknown and not entry.promised, None, unknown


def ledger_view(state: engine.State, world: engine.World) -> list[LedgerView]:
    """The open commissions; none once an ending is fixed, when the ledger is frozen and nothing on it falls due."""
    return [] if engine.frozen(state) else [ledger_entry(state, world, o.visit, o.due) for o in state.ledger]
