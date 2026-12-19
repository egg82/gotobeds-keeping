"""What a candidate of the ending-scene search (`endings.py`) plays beside its aims, and the leanings toward a colouring
(`engine/endings/colour.py`). A candidate's player is the steered player of its aims, which never walks into the marsh,
ending the slot in place of a working it refuses or a renewal of a ring it leaves to lapse, and staying up as its
`stays` says. Staying up is a night's sleep paid, never a working, so it moves only the colouring.

The leanings, by the colouring a scene's `when` waits on:

- sleep: stay up on every night whose morning brings nobody;
- memories: every forgetting worked, into its case's first outcome (the wish kept), never paying years, then tying and
  calling back nothing new (a hung ring is still renewed, for a scene on Boots that fit), then never renewing; and stay up on a night the rules offer it (work owed that can be done tonight) whose morning brings
  nobody, while that, with the releasings still owed, leaves sleep under memories and the payments still few enough
  for the light version, so memories can lead;
- light: tying and calling back nothing new, then never renewing a ring (a keeping asked for still pays, when the scene
  needs one held);
- few, some or many customers in The shop: every route on file, with the back room never opened, so each promise owing
  night work lapses; for some or many, the player declines any new promise at the counter once the promises broken and
  still owed reach the most the counter's record band allows (`standing/record.py`: `POOR_BROKEN` - 1 for mixed,
  `KEPT_BROKEN` for kept), since the routes alone break more than either holds;
- Ebba at the back step (a `when` on the marsh's post naming only `step`): every visit a route leaves unserved served
  by the work it forbids and no name written (`workings.py`), so the workings bring her there before the ending; a
  visit the scene itself waits on is left to the scene's own steering;
- two or more rings hung together (`crowded`): the visit that hangs them declined, and staying up on every free night and on the
  night they give way."""

import random
from dataclasses import dataclass, replace

from gotobeds_app.content import Library
from gotobeds_app.engine import (
    DECLINED, LIGHT_MOST, SHOP_COLOURS, CallBack, Command, Decline, EndSlot, Refused, Renew, State, StayUp, Thread, When, World,
    apply, holds_through, payments, release_work, renewals, stay_up_offer, takes_last_years,
)
from gotobeds_app.engine.standing.record import KEPT_BROKEN, POOR_BROKEN, record

from ..branches.routes import on_its_last_night
from ..branches.shop import BACK_ROOM
from ..branches.steer import Aim, once_per_state, steered, stocking
from ..players import Player
from .workings import working_aims

YEARS = (Thread, Renew, CallBack)
"""The workings paid in years."""
NEW_YEARS = (Thread, CallBack)
"""The workings paid in years that are new: a ring already hung may still be renewed."""
FREE = "free"
"""Stay up on every night whose morning brings nobody, and on one when more rings give way than the night's hours can renew
(that morning's beats come in its afternoon, so nobody is missed)."""
TOPUP = "topup"
"""Stay up on a night the rules offer it, whose morning brings nobody, while sleep (with the releasings still owed)
stays under memories and the payments light."""


@dataclass(frozen=True)
class Candidate:
    aims: tuple[Aim, ...]
    refuse: tuple[type, ...] = ()
    """The workings its player never does."""
    unrenewed: frozenset[str] = frozenset()
    """The rings its player never renews, so they lapse."""
    stays: str | None = None
    """When its player stays up: `FREE`, `TOPUP` or never."""
    late: bool = False
    """Its player renews each ring only on the last night it holds, as its route says."""
    breaks: int | None = None
    """Promises broken and still owed from which its player declines any new promise at the counter, or no limit."""
    makes: frozenset[str] = frozenset()
    """The recipes (or `"any"`) its player makes where it would end a day slot, until made (`steer.stocking`)."""
    obliging: bool = False
    """Its player serves each ordinary customer what they asked."""
    walks: int | None = None
    """The first day its player takes the working that brings the years to the limit, and so walks into the marsh, or never."""
    pays: int | None = None
    """The most workings its player pays for in years, or no limit."""


@dataclass(frozen=True)
class Leaning:
    lean: dict[str, str]
    """The aims it serves the visits a route leaves unserved by (`endings._leaned`)."""
    refusals: tuple[tuple[type, ...], ...]
    stays: str | None = None
    every_route: bool = False
    """It plays every route on file, not only those to the scene's ending."""
    breaks: int | None = None
    """Its candidates' `breaks`."""
    obliging: bool = False
    """Its candidates' `obliging`."""


def forgettings(library: Library) -> dict[str, str]:
    """Each visit with a reply owed a forgetting, with that forgetting case's first outcome."""
    world = library.world()
    return {v.id: next(iter(library.forgettings[r.forgets].outcomes.values()))
            for v in world.content.visits for r in v.on_outcome.values() if r.forgets is not None}


def recorded(when: When) -> tuple[Leaning, ...]:
    """The leanings toward the counter's record `when` waits on: a cause of wrong remedies, then a band whose most broken
    promises cap the player (`standing/record.py`); none when it waits on neither, or on a band that is only poor."""
    causes = {s for c in when.conditions if c.record == "cause" for s in c.states}
    bands = {s for c in when.conditions if c.record == "counter" for s in c.states}
    if causes and causes <= {"wrong", "both"}:
        return (Leaning({}, ((),), obliging=True),)
    if bands & {"kept", "mixed"}:
        return (Leaning({}, ((),), breaks=KEPT_BROKEN if "kept" in bands else POOR_BROKEN - 1),)
    return ()


def leanings(library: Library, when: When) -> tuple[Leaning, ...]:
    """The leanings toward the colourings `when`'s conditions on an ending name, when they name only one of them, and
    toward the counter's record it waits on, which a colouring's leaning takes on beside its own."""
    coloured, wanted = _coloured(library, when), recorded(when)
    if not coloured and not wanted:
        return posted(library, when) or crowded(library, when)
    if not coloured or not wanted:
        return coloured or wanted
    return tuple(replace(c, obliging=any(w.obliging for w in wanted)) for c in coloured)


def posted(library: Library, when: When) -> tuple[Leaning, ...]:
    """The leaning toward Ebba at the back step, when `when` waits on the post naming only that band. It leaves alone
    each visit `when` waits on, so the scene's own steering of it holds (a visit it waits on unserved stays so)."""
    if not any(c.hold == "post" and set(c.states) == {"step"} for c in when.conditions):
        return ()
    own = {c.beat for c in when.conditions}
    return (Leaning({v: o for v, o in working_aims(library.world()).items() if v not in own}, ((),)),)


def crowded(library: Library, when: When) -> tuple[Leaning, ...]:
    """The leaning toward two or more rings hung together, when `when` waits on them (Mother Sedge's almswoman's and
    girl's fall due on one night, so the second is renewed only on a night stayed up): the visit that hangs them declined, which
    leaves each hung, and staying up as `FREE` does."""
    hung = {c.ring for c in when.conditions if c.ring is not None and "hung" in c.states}
    visits = {v.id: DECLINED for v in library.world().content.visits if hung & set(v.hangs)}
    return (Leaning(visits, ((),), FREE),) if len(hung) > 1 and visits else ()


def _coloured(library: Library, when: When) -> tuple[Leaning, ...]:
    named = {s for c in when.conditions if c.ending is not None for s in c.states}
    if named == {"sleep"}:
        return (Leaning({}, ((),), FREE),)
    if named == {"memories"}:
        return (Leaning(forgettings(library), (YEARS, NEW_YEARS, (Renew,)), TOPUP),)
    if named == {"light"}:
        return (Leaning({}, (NEW_YEARS, (Renew,))),)
    if named and named <= set(SHOP_COLOURS):
        breaks = (None, POOR_BROKEN - 1, KEPT_BROKEN)[max(SHOP_COLOURS.index(c) for c in named)]
        return (Leaning({}, (BACK_ROOM,), every_route=True, breaks=breaks),)
    return ()


def unrenewed(when: When) -> frozenset[str]:
    """The rings `when` waits on lapsed or otherwise gone (any state but `hung`, `lapsed` among them)."""
    return frozenset(c.ring for c in when.conditions if c.ring is not None and "hung" not in c.states and "lapsed" in c.states)


def to_make(when: When) -> frozenset[str]:
    """The recipes (or `"any"`) `when` waits on made and nothing else."""
    return frozenset(c.made for c in when.conditions if c.made is not None and set(c.states) == {"made"})


def _giving_way(state: State, world: World, candidate: Candidate) -> bool:
    """More of the rings the candidate renews give way after tonight than the hours left can renew."""
    if Renew in candidate.refuse:
        return False
    last = {h.ring for h in state.wall if holds_through(world, h) == state.day} - candidate.unrenewed
    return sum(r.hours for r in renewals(state, world) if r.ring in last) > state.hours_left


def _stays(state: State, world: World, candidate: Candidate) -> bool:
    stays = candidate.stays
    if stays is None:
        return False
    offer = stay_up_offer(state, world)
    if offer is None or offer.refused is not None:
        return False
    if offer.later:
        return stays == FREE and _giving_way(state, world, candidate)
    paid = payments(state)
    owed = paid["sleep"] + len(release_work(state, world))
    return stays == FREE or (owed + 1 < paid["memories"] and sum(paid.values()) <= LIGHT_MOST)


def _capped(state: State, world: World, command: Command, breaks: int) -> Command:
    """`command`, or a decline in its place when it makes a new promise at the counter once `breaks` promises are broken
    or still owed."""
    visit = getattr(command, "visit", None)
    if visit is None or any(o.visit == visit and o.promised for o in state.ledger):
        return command
    if record(state, world).broken + sum(o.promised for o in state.ledger) < breaks:
        return command
    try:
        after = apply(state, command, world)
    except Refused:
        return command
    return Decline(visit) if any(o.visit == visit and o.promised for o in after.ledger) else command


def candidate_player(world: World, candidate: Candidate) -> Player:
    """The player of `candidate`."""
    player = steered(candidate.aims, walks=candidate.walks is not None, obliging=candidate.obliging)
    if candidate.makes:
        player = stocking(player, None if "any" in candidate.makes else candidate.makes)

    def chooser(state: State, library: Library, world: World, rng: random.Random) -> Command:
        if _stays(state, world, candidate):
            return StayUp()
        command = player(state, library, world, rng)
        refused = isinstance(command, candidate.refuse) or isinstance(command, Renew) and command.ring in candidate.unrenewed
        paid_up = candidate.pays is not None and isinstance(command, YEARS) and payments(state)["years"] >= candidate.pays
        early = candidate.walks is not None and state.day < candidate.walks and isinstance(command, YEARS) and takes_last_years(state, world)
        if refused or paid_up or early:
            return EndSlot()
        if candidate.breaks is not None:
            command = _capped(state, world, command, candidate.breaks)
        return on_its_last_night(state, world, command) if candidate.late else command

    return once_per_state(chooser)
