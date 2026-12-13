"""The back room, the shopkeeper's costs and each patron's trust, as the play routes show them."""

from typing import Literal

from pydantic import BaseModel

from .. import engine
from .counter_views import PersonView, person
from .day_views import DayView, day_at, mark_day
from .line_views import LineView, line_view


ONE_TAP_RELEASE_LINE = "There's only the one way to take this cord down."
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
    one_tap: bool
    """It plays in one tap, with no releasing surface: it has one winning charm set and no guided First. `unthread`
    with `charms` empty does it."""
    line: str | None
    """The shop's narration under the ring on a one-tap releasing's screen, saying why there is nothing to decide; None
    when the releasing has a choice in it."""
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


class TrustView(BaseModel):
    patron: PersonView
    trust: int
    """Rises as promises to them are kept, more for the real problem said aloud; falls when promised work lapses."""


class KeptLabelView(BaseModel):
    """The label the shopkeeper kept back when the blank labels were written in (State.kept_label)."""

    name: str | None
    """The words on it, in the shopkeeper's own hand: the keeper's name (Ebba's) or a scene's `label`; None for a label
    they can't place."""


class CostsView(BaseModel):
    """What the workings have cost the shopkeeper."""

    years_spent: int
    next_keeping_years: int
    """What the next keeping or calling back costs."""
    years_limit: int
    """At this many years spent the shopkeeper walks into the marsh."""
    takes_last_years: bool
    """The next keeping, renewal or calling back brings the years spent to the limit: its price says that the shopkeeper
    walks into the marsh at dawn, the ending that follows."""
    years_after_next: int
    """The years spent once the next keeping, renewal or calling back is paid: exactly what paying it leaves."""
    room_after_next: int | None
    """How many more of them, at the prices that follow, still leave the years spent under the limit once the next is
    paid; the one after those takes the last years. Set only when that is `ROOM_SHOWN` or fewer, for the price to say; None otherwise, and when the next one takes the last years (`takes_last_years`)."""
    mornings_slept: int
    """Mornings slept through, paid for releasings and staying up."""
    sleep_band: int
    """How far the sleep spent shows, 0 for none: the shop looks later at every hour by it."""
    memories_spent: int
    """Memories spent: each one a blank label on Ebba's jars until the recipe is made again."""
    next_memory: str | None
    """The remedy whose label the next forgetting blanks (the one made most often, ties to the latest); None when nothing
    has been made."""
    forgot_ebba: bool
    """The shopkeeper has forgotten Ebba (an ending's scene wrote it): from then on the page names nothing as hers."""
    kept_label: KeptLabelView | None
    """The label the shopkeeper kept back, beside the blank labels; None before an ending's scene keeps one."""
    blank_line: LineView | None
    """What a tap on a blank jar says (`figure.jar`); None only when the content has no figure."""


def _renewal(r: engine.Renewal, sticks: bool | None, mark_on: DayView | None) -> RenewalView:
    return RenewalView(hours=r.hours, years=r.years, workable=r.refused is None, refused=r.refused, sticks_mark=sticks,
                       mark_on=mark_on, line=RENEWAL_LINE, night_work=r.night_work)


def ring_view(state: engine.State, world: engine.World, h: engine.Hung, renewable: bool = True) -> RingView:
    """`h` as the wall draws it; `renewable` False leaves out the renewal, for a ring shown read-only."""
    ring = next(r for r in world.content.rings if r.id == h.ring)
    sticks = engine.sticks_next(state, world, 1)
    renewal = next((_renewal(r, sticks, mark_day(state, world)) for r in engine.renewals(state, world) if r.ring == h.ring), None) if renewable else None
    through, due = (None, None) if engine.frozen(state) else (engine.holds_through(world, h), h.due)
    return RingView(ring=h.ring, name=ring.name, asked_by=person(world.content, ring.villager),
                    kept=None if ring.kept is None else person(world.content, ring.kept),
                    due=None if due is None else day_at(state, world, due), is_due=due is not None and engine.is_due(state, h),
                    holds_through=None if through is None else day_at(state, world, through), renewal=renewal,
                    let_lapse=h.let_lapse)


def wall_view(state: engine.State, world: engine.World) -> list[RingView]:
    return [ring_view(state, world, h) for h in state.wall]


def night_work_view(state: engine.State, world: engine.World) -> list[NightWorkView]:
    return [NightWorkView(visit=w.visit, ring=w.ring, threading=w.threading, due=day_at(state, world, w.due),
                          hours=w.hours, years=w.years, side=_side_price(state, world, w.years_side),
                          workable=w.refused is None, refused=w.refused,
                          sticks_mark=engine.sticks_next(state, world, 1), mark_on=mark_day(state, world), holds_till=day_at(state, world, w.holds_till),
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


def release_work_view(state: engine.State, world: engine.World) -> list[ReleaseWorkView]:
    stay_open = (offer := engine.stay_up_offer(state, world)) is not None and offer.refused is None
    return [ReleaseWorkView(visit=w.visit, release=w.release, ring=w.ring, due=day_at(state, world, w.due),
                            hours=w.hours, sleeps=day_at(state, world, w.sleeps),
                            later=[p for b in w.later if (p := _who(world, b)) is not None], workable=w.refused is None,
                            refused=w.refused, spent_by=engine.morning_spent_by(state), rules_out_stay_up=stay_open,
                            sticks_mark=engine.sticks_next(state, world, -1), mark_on=mark_day(state, world), one_tap=w.one_tap,
                            line=ONE_TAP_RELEASE_LINE if w.one_tap else None,
                            first=not engine.board_shown(state, world))
            for w in engine.release_work(state, world)]


def stay_up_view(state: engine.State, world: engine.World) -> StayUpView | None:
    offer = engine.stay_up_offer(state, world)
    if offer is None:
        return None
    return StayUpView(hours=offer.hours, sleeps=day_at(state, world, offer.sleeps),
                      later=[p for b in offer.later if (p := _who(world, b)) is not None], workable=offer.refused is None,
                      refused=offer.refused, spent_by=engine.morning_spent_by(state),
                      rules_out_releasing=offer.refused is None and bool(engine.release_work(state, world)))


def trust_view(state: engine.State, world: engine.World) -> list[TrustView]:
    """Every patron in content order, 0 for one never moved."""
    return [TrustView(patron=person(world.content, v.id), trust=engine.trust(state, v.id))
            for v in world.content.villagers if v.role == "patron"]


def costs_view(state: engine.State, world: engine.World) -> CostsView:
    at_stake = engine.memory_at_stake(state)
    recipe = next((r for r in world.content.recipes if r.id == at_stake), None)
    next_memory = None if recipe is None else next(r.name for r in world.content.remedies if r.id == recipe.makes)
    return CostsView(years_spent=engine.years_spent(state, world), next_keeping_years=engine.keeping_price(state),
                     years_limit=engine.YEARS_LIMIT, takes_last_years=engine.takes_last_years(state, world),
                     years_after_next=engine.years_after_next(state, world), room_after_next=engine.room_shown(state, world),
                     mornings_slept=engine.mornings_slept(state),
                     sleep_band=engine.sleep_band(state), memories_spent=engine.memories_spent(state),
                     next_memory=next_memory, forgot_ebba=state.forgot_ebba, kept_label=_kept(state, world),
                     blank_line=None if world.content.figure is None else line_view(world.content, world.content.figure.jar, state))


def _kept(state: engine.State, world: engine.World) -> KeptLabelView | None:
    if state.kept_label is None:
        return None
    keeper = next((v.name for v in world.content.villagers if v.role == "keeper"), None)
    scene = next((s for s in world.content.scenes if s.id == state.kept_label), None)
    if scene is not None:
        return KeptLabelView(name=scene.label)
    return KeptLabelView(name=keeper if state.kept_label == "her_name" else None)
