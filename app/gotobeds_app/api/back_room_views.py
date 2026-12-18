"""The back room, as the play routes show it."""

from typing import Literal, NamedTuple

from pydantic import BaseModel

from .. import engine
from .counter_views import PersonView, person
from .day_views import DayView, day_at, mark_day


ONE_TAP_RELEASE_LINE = "There's only the one way to take this cord down."
ONE_TAP_LET_OUT_LINE = "You let the cord out. You don't take it down."
RENEWAL_LINE = "You'll tie the same knots again, in the same places."


class RenewalView(BaseModel):
    """Renewing a slack ring from the wall, done at night by the `renew` command."""

    hours: int
    """Hours of the night it takes: stated before the player commits, and exactly what it costs."""
    years: int
    """Years renewing it costs the shopkeeper; exactly what it costs."""
    workable: bool
    """`renew` would be accepted now: it is night and the night has the hours. One tap renews it; there is no threading."""
    refused: str | None
    """Why `renew` would be refused now, the engine's code (`not_night`, `not_enough_hours`, `slot_closed`); None when workable."""
    line: str
    """The shop's narration under the ring on the renewal's screen: why there is nothing to decide."""
    sticks_mark: bool | None
    """Done tonight, the next reading of the water mark is stuck, counting this week's workings and releasings so far;
    None when no reading comes."""
    mark_on: DayView | None
    """The day of that reading, the one `sticks_mark` is about; None with it."""
    flips_mark: bool
    """Done tonight, it turns that reading from one that stands still, as the week's workings and releasings stand (what an
    earlier working's preview said), to one that moves: the price says the mark will move "after all"."""
    night_work: bool
    """The night's work lists it too, its last renewable night falling in the week strip's week: it is renewed from its
    night slip, and the wall's bar offers no renew of its own."""


class RingView(BaseModel):
    """A keeping in place, hanging on the back-room wall."""

    ring: str
    """The ring id: what a ledger entry's `works` names."""
    name: str
    asked_by: PersonView
    kept: PersonView | None
    """Who the ring keeps, whose face it shows; None for someone with no portrait, or a thing, which shows no face."""
    """The patron whose keeping it is (the wall says it is "for" them). Who asked for it outright is not shown."""
    due: DayView | None
    """The day it falls due: tight before it, needing renewal from it. None for a calling back, which hangs with no due
    date and never slackens or gives way, and for every ring once an ending is fixed, when the wall is frozen."""
    is_due: bool
    """It is due today or was due before: the page draws it slack."""
    holds_through: DayView | None
    """The last day it holds unrenewed: it gives way as the next day begins. Slack from `due` until then. None with `due`."""
    renewal: RenewalView | None
    """What renewing it costs, while it hangs slack; None while it is tight, when there is nothing to renew."""
    let_lapse: bool
    """The shopkeeper chose to let it give way: it never offers a renewal, and gives way after `holds_through`."""
    gives_way: str | None
    """What comes back if it gives way, in one sentence. None with `due`: a calling back, and every ring once an ending is
    fixed, which holds."""


class SidePriceView(BaseModel):
    """What a threading costs when its ring holds the side effect too: a year over the night work's `years`, and the
    figures `CostsView` gives for the next working, as they stand at that price (docs/decisions/workings.md, "A working
    may win with a side effect")."""

    years: int
    takes_last_years: bool
    years_after_next: int
    room_after_next: int | None
    """As `CostsView.room_after_next`, at the side price."""


class NightWorkView(BaseModel):
    """A commission owed a threading, done in the back room at night by the `thread` command."""

    visit: str
    """What `thread` names as `visit`."""
    ring: str
    threading: str
    """The ring threading case to play, for `GET /api/threadings/{case_id}`."""
    due: DayView
    """The last day it may be done."""
    hours: int
    """Hours of the night it takes: stated before the player commits, and exactly what it costs."""
    years: int
    """Years tying it off costs the shopkeeper, paid only by a ring that holds; exactly what it costs."""
    side: SidePriceView | None
    """What tying it off costs when the ring holds its side effect too, which the threading's `side` names; None when
    it has none."""
    workable: bool
    """`thread` would be accepted now with a ring that holds: it is night and the night has the hours."""
    refused: str | None
    """Why `thread` would be refused before the ring is read, the engine's code; None when workable."""
    holds_till: DayView
    """The day the ring is due once tied tonight: tight until then, whatever the ask named."""
    sticks_mark: bool | None
    """As `RenewalView.sticks_mark`."""
    mark_on: DayView | None
    """As `RenewalView.mark_on`."""
    flips_mark: bool
    """As `RenewalView.flips_mark`."""
    first: bool
    """The first case of this working the save has met: its guided First plays on this case, whichever it is
    (`engine.first_working`)."""


class ReleaseWorkView(BaseModel):
    """A commission owed a releasing, done in the back room at night by the `unthread` command: the unthread's commit
    preview."""

    visit: str
    """What `unthread` names as `visit`."""
    release: str
    """The releasing case to play, for `GET /api/saves/{save_id}/unthreadings/{case_id}`."""
    ring: str
    """The wall ring it releases from; a releasing that leaves nothing held takes it off the wall."""
    due: DayView
    """The last day it may be done."""
    hours: int
    """Hours of the night it takes: stated before the player commits, and exactly what it costs."""
    sleeps: DayView
    """The day whose morning the shopkeeper sleeps through, paid only by a plan that releases: always tomorrow."""
    later: list[PersonView]
    """Who that morning would bring, in order: they come in its afternoon instead, so nothing is lost unannounced."""
    workable: bool
    """`unthread` would be accepted now with a plan that releases: it is night and the night has the hours."""
    refused: str | None
    """Why `unthread` would be refused before the ring is read, the engine's code; None when workable."""
    spent_by: Literal["releasing", "stay_up"] | None
    """What already paid tomorrow morning's sleep tonight (why `refused` is `already_asleep`); None while unspent."""
    rules_out_stay_up: bool
    """Staying up is still open, and doing this rules it out: a night spends one morning."""
    sticks_mark: bool | None
    """As `RenewalView.sticks_mark`."""
    mark_on: DayView | None
    """As `RenewalView.mark_on`."""
    flips_mark: bool
    """As `RenewalView.flips_mark`."""
    one_tap: bool
    """It plays in one tap, with no releasing surface: it has one winning charm set and no guided First. `unthread`
    with `charms` empty does it."""
    button: str
    """What the card that opens it says: the part it lets out, when it frees only part of its keeping; else the ring by
    name, "Unthread Kit's keeping" when it plays in one tap."""
    title: str
    """The heading of the screen or board the card opens: the part it lets out, or the ring's name."""
    line: str | None
    """The shop's narration under the ring on a one-tap releasing's screen, saying why there is nothing to decide; None
    when the releasing has a choice in it."""
    action: str | None
    """What the one-tap screen's control says; None when the releasing has a choice in it, whose board has its own."""
    first: bool
    """No releasing has opened on its board yet (`engine.board_shown`): the first one that draws a board plays its guided
    First."""


class StayUpView(BaseModel):
    """Staying up the night, done in the back room by the `stay_up` command: its commit preview."""

    hours: int
    """Hours of work it buys: stated before the player commits, and exactly what it gives."""
    sleeps: DayView
    """The day whose morning it costs: always tomorrow."""
    later: list[PersonView]
    """Who that morning would bring, in order: they come in its afternoon instead, so nothing is lost unannounced."""
    workable: bool
    """`stay_up` would be accepted now."""
    refused: str | None
    """Why `stay_up` would be refused now, the engine's code (`already_asleep`, `slot_closed`); None when workable."""
    spent_by: Literal["releasing", "stay_up"] | None
    """As `ReleaseWorkView.spent_by`."""
    rules_out_releasing: bool
    """A releasing is still owed tonight and staying up rules it out: a night spends at most one morning."""


def _renewal(r: engine.Renewal, sticks: bool | None, mark_on: DayView | None, flips: bool) -> RenewalView:
    return RenewalView(hours=r.hours, years=r.years, workable=r.refused is None, refused=r.refused, sticks_mark=sticks,
                       mark_on=mark_on, flips_mark=flips, line=RENEWAL_LINE, night_work=r.night_work)


def ring_view(state: engine.State, world: engine.World, h: engine.Hung, renewable: bool = True) -> RingView:
    """`h` as the wall draws it; `renewable` False leaves out the renewal, for a ring shown read-only."""
    ring = next(r for r in world.content.rings if r.id == h.ring)
    sticks = engine.sticks_next(state, world, 1)
    renewal = next((_renewal(r, sticks, mark_day(state, world), engine.flips_next(state, world, 1)) for r in engine.renewals(state, world) if r.ring == h.ring), None) if renewable else None
    through, due = (None, None) if engine.frozen(state) else (engine.holds_through(world, h), h.due)
    return RingView(ring=h.ring, name=ring.name, asked_by=person(world.content, ring.villager),
                    kept=None if ring.kept is None else person(world.content, ring.kept),
                    due=None if due is None else day_at(state, world, due), is_due=due is not None and engine.is_due(state, h),
                    holds_through=None if through is None else day_at(state, world, through), renewal=renewal,
                    let_lapse=h.let_lapse, gives_way=None if due is None else ring.gives_way)


def wall_view(state: engine.State, world: engine.World) -> list[RingView]:
    return [ring_view(state, world, h) for h in state.wall]


def night_work_view(state: engine.State, world: engine.World) -> list[NightWorkView]:
    return [NightWorkView(visit=w.visit, ring=w.ring, threading=w.threading, due=day_at(state, world, w.due),
                          hours=w.hours, years=w.years, side=_side_price(state, world, w.years_side),
                          workable=w.refused is None, refused=w.refused,
                          sticks_mark=engine.sticks_next(state, world, 1), mark_on=mark_day(state, world),
                          flips_mark=engine.flips_next(state, world, 1), holds_till=day_at(state, world, w.holds_till),
                          first=engine.first_working(state, "keeping"))
            for w in engine.night_work(state, world)]


def _side_price(state: engine.State, world: engine.World, years: int | None) -> SidePriceView | None:
    if years is None:
        return None
    return SidePriceView(years=years, takes_last_years=engine.takes_last_years(state, world, engine.SIDE_YEARS),
                         years_after_next=engine.years_after_next(state, world, engine.SIDE_YEARS),
                         room_after_next=engine.room_shown(state, world, engine.SIDE_YEARS))


def _who(world: engine.World, beat: str) -> PersonView | None:
    visit = next((v for v in world.content.visits if v.id == beat), None)
    return None if visit is None else person(world.content, visit.villager)


class _ReleaseWords(NamedTuple):
    """`ReleaseWorkView`'s fields of the same names."""
    button: str
    title: str
    line: str | None
    action: str | None


def _release_words(world: engine.World, w: engine.ReleaseWork) -> _ReleaseWords:
    """The words of `w`'s card and the screen it opens, all chosen here so that they can't disagree."""
    card = world.releases[w.release].card
    ring = next(r for r in world.content.rings if r.id == w.ring)
    if card is None:
        button, title = f"Unthread {ring.subject}" if w.one_tap else ring.name, ring.name
        line, action = ONE_TAP_RELEASE_LINE, "Unthread it"
    else:
        button, title = card.button, card.title
        line, action = ONE_TAP_LET_OUT_LINE, "Let it out"
    return _ReleaseWords(button, title, line if w.one_tap else None, action if w.one_tap else None)


def release_work_view(state: engine.State, world: engine.World) -> list[ReleaseWorkView]:
    stay_open = (offer := engine.stay_up_offer(state, world)) is not None and offer.refused is None
    return [ReleaseWorkView(visit=w.visit, release=w.release, ring=w.ring, due=day_at(state, world, w.due),
                            hours=w.hours, sleeps=day_at(state, world, w.sleeps),
                            later=[p for b in w.later if (p := _who(world, b)) is not None], workable=w.refused is None,
                            refused=w.refused, spent_by=engine.morning_spent_by(state), rules_out_stay_up=stay_open,
                            sticks_mark=engine.sticks_next(state, world, -1), mark_on=mark_day(state, world),
                            flips_mark=engine.flips_next(state, world, -1), one_tap=w.one_tap,
                            button=words.button, title=words.title, line=words.line, action=words.action,
                            first=not engine.board_shown(state, world))
            for w in engine.release_work(state, world) for words in [_release_words(world, w)]]


def stay_up_view(state: engine.State, world: engine.World) -> StayUpView | None:
    offer = engine.stay_up_offer(state, world)
    if offer is None:
        return None
    return StayUpView(hours=offer.hours, sleeps=day_at(state, world, offer.sleeps),
                      later=[p for b in offer.later if (p := _who(world, b)) is not None], workable=offer.refused is None,
                      refused=offer.refused, spent_by=engine.morning_spent_by(state),
                      rules_out_releasing=offer.refused is None and bool(engine.release_work(state, world)))
