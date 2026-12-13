"""A steered player: the `diligent` player, except that each aimed beat is played into the state it aims at (an outcome
id, `"none"`, `"left"`, `"declined"`, `"traded"`, `"seen"`, `"open"`, `"owed"` or `"lapsed"`; `engine.standing`; or
`lapsed:<outcome>`, `steering/lapsed.py`), and it never waits."""

import random
from collections.abc import Iterator

from gotobeds_app.content import Library
from gotobeds_app.engine import (
    DECLINED, TRADE_HOURS, Burn, CallBack, Choose, Command, Decline, EndSlot, Make, Next, Refused, Renew, Reply, Serve, SetAside,
    Slot, Source, State, Recipe, Thread, Trade, Visit, WaitFor, World, call_work, counter, forget_work, guided_open, known_recipes, makeable,
    memories_at_stake, night_work, offers, room_after_next, standing, stopped, takes_last_years, apply,
)
from gotobeds_app.minigames import bottle, forget, ring

from ..players import Player, source_for, working_player
from ..players.declining import Declined, Why, promised_kind
from ..players.picks import take
from .holds.guided import LAPSED, leaves_alone
from .holds.late import AFTER
from .steering.lapsed import LAPSE
from .terms import PREFIX, toward_terms

Aim = tuple[str, str]
"""(beat id, the state to play it into)."""

LEAVE_ALONE = frozenset({"none", "open", "owed", LAPSED})
"""Aims reached by not finishing the beat: once it stands so, nothing touches it again."""


def leaves_alone_after(aim: str) -> bool:
    """`aim` is reached by not finishing its beat: one of `LEAVE_ALONE`, or a promise made and let lapse (`LAPSE`)."""
    return aim in LEAVE_ALONE or aim.startswith(LAPSE)


def results_left(library: Library, outcome: str, reply: Reply | None) -> set[str]:
    """What a serve ending in `outcome` can leave its visit's result as: the outcome, or, when its reply owes a ring,
    each result the ring's threading records once it holds, or, when it owes a releasing, the result that records."""
    ring = None if reply is None or reply.works is None else next(
        (r for r in library.content.rings if r.id == reply.works), None)
    keeping = None if ring is None or ring.threading is None else library.threadings.get(ring.threading)
    release = None if reply is None or reply.releases is None else library.unthreadings.get(reply.releases)
    return {outcome, *(keeping.outcomes if keeping is not None else ()),
            *((release.case.outcome,) if release is not None else ())}


def _serves(library: Library, visit: Visit, outcome: str | None) -> Iterator[Serve]:
    """The serves of `visit` the grimoire lists whose remedy ends in `outcome` (or owes a threading that records it),
    or in work owed when it is None."""
    case = library.cases[visit.case or ""]
    for condition, remedies in case.treats.items():
        for r in remedies:
            o = case.remedy(r).outcome
            reply = visit.on_outcome.get(o)
            owes = reply is not None and reply.owes_work
            if (outcome in results_left(library, o, reply)) if outcome is not None else owes:
                yield Serve(visit.id, condition, r)


def _memory(state: State, world: World, fresh: list[Recipe]) -> Command | None:
    """A step toward making one of `fresh`, a recipe not yet made: the make of the first that can be made now, else a
    sourcing that brings an input of one, else the make of a remedy a sourcing bringing such an input takes as its
    price and the shop holds none of; None when none of these is open now."""
    ready = {r.id for r in makeable(state, world)}
    wanted = {x for r in fresh for x, _ in r.inputs}
    priced = {m for o in offers(state, world) if o.refused == "not_in_stock" and any(x in wanted for x, _ in o.sourcing.brings)
              for m in o.sourcing.wants}
    return (next((Make(r.id) for r in fresh if r.id in ready), None)
            or next((c for r in fresh if (c := source_for(state, world, {r.makes}, set())) is not None), None)
            or next((Make(r.id) for r in makeable(state, world) if r.makes in priced), None))


def _burn_toward(state: State, library: Library, world: World, visit: Visit, aim: str) -> Command | None:
    """The command that works `visit`'s owed forgetting toward the outcome `aim` names (a case with a wish ends two ways):
    a make of a recipe not yet made while the winning plan that ends so would burn more herbs than there are memories to
    pay with, then the burn itself once the night allows it; None when no plan ends so or nothing can be made, which
    leaves it to the diligent player."""
    entry = next(o for o in state.ledger if o.visit == visit.id and o.forgets is not None)
    case = library.forgettings[entry.forgets or ""]
    plan = next((p for p in forget.winners(case) if case.outcomes[forget.reading(case, p).verdict or ""] == aim), None)
    if plan is None:
        return None
    herbs = len(forget.reading(case, plan).burnt)
    if len(memories_at_stake(state, herbs)) < herbs:
        fresh = [r for r in known_recipes(state, world) if r.id not in dict(state.made) and not stopped(world, r)]
        return _memory(state, world, fresh) or (EndSlot() if state.slot is Slot.NIGHT else None)
    work = next((w for w in forget_work(state, world) if w.visit == visit.id and w.refused is None), None)
    return None if work is None else Burn(visit.id, plan.light or "", plan.wet, plan.cut)


def _thread_toward(state: State, library: Library, world: World, visit: Visit, aim: str) -> Command | None:
    """The `Thread` that ties `visit`'s owed keeping with its side effect when `aim` is one of the side's outcomes (the
    diligent player ties the first winner, a clean one), once the night allows it; None otherwise."""
    work = next((w for w in night_work(state, world) if w.visit == visit.id and w.refused is None), None)
    case = None if work is None else library.threadings[work.threading]
    if work is None or case is None or case.side is None or aim not in case.side.holds.values():
        return None
    won = next((r for r in ring.winners(case) if ring.commit(case, ring.Plan(r.charms)).outcome == aim), None)
    return None if won is None else Thread(visit.id, won.charms)


def _call_toward(state: State, library: Library, world: World, visit: Visit, aim: str) -> Command | None:
    """The `CallBack` that seals `visit`'s owed calling into the outcome `aim` names, once the night allows it; None when
    no bottle calls so."""
    work = next((w for w in call_work(state, world) if w.visit == visit.id and w.refused is None), None)
    if work is None:
        return None
    won = next((b for b in bottle.winners(library.callings[work.calling].case) if world.callings[work.calling].seal(b).outcome == aim), None)
    return None if won is None else CallBack(visit.id, won)


def _toward(state: State, library: Library, world: World, visit: Visit, aim: str) -> Command | None:
    """The command that moves `visit` toward `aim` now, or None to leave the choice to the diligent player. A guided
    First's visit at the counter holds the day (`engine/counter/guided/__init__.py`), so only a serve moves anything then."""
    command = _aimed_at(state, library, world, visit, aim)
    if guided_open(state, world) is None or isinstance(command, Serve):
        return command
    return leaves_alone(state, library, world, visit) if isinstance(command, Next) else None


def _aimed_at(state: State, library: Library, world: World, visit: Visit, aim: str) -> Command | None:
    if aim.startswith(AFTER):
        return None
    if aim.startswith(PREFIX):
        return toward_terms(state, library, world, visit, aim.removeprefix(PREFIX))
    at_counter = counter(state, world) == visit.id
    if aim.startswith(LAPSE):
        return _promise(state, library, visit, aim.removeprefix(LAPSE)) if at_counter else None
    now = standing(state, visit.id)
    if aim == DECLINED:
        return Decline(visit.id) if now in ("unmet", "open") and (at_counter or now == "open") else None
    if visit.kind == "trade":
        return (Trade(visit.id) if aim == "traded" and state.hours_left >= TRADE_HOURS else Next()) if at_counter else None
    if visit.kind == "ask":
        if any(o.visit == visit.id and o.forgets is not None for o in state.ledger):
            return _burn_toward(state, library, world, visit, aim)
        if any(o.visit == visit.id and o.works is not None for o in state.ledger):
            return _thread_toward(state, library, world, visit, aim)
        if any(o.visit == visit.id and o.calls is not None for o in state.ledger):
            return _call_toward(state, library, world, visit, aim)
        if not at_counter or any(o.visit == visit.id for o in state.ledger):
            return None
        pick = aim if aim in visit.on_outcome else visit.picks[0].outcome
        return Next() if aim == "left" else take(library, visit, pick)
    if now not in ("unmet", "open") or (now == "unmet" and not at_counter):
        return None
    if aim in ("none", "open", "left"):
        return Next() if at_counter else None
    return next(_serves(library, visit, None if aim in ("owed", LAPSED) else aim), None)


def _promise(state: State, library: Library, visit: Visit, outcome: str) -> Command | None:
    """The reply to `visit` at the counter whose outcome is `outcome`, once: the run leaves the work it owes undone."""
    if standing(state, visit.id) not in ("unmet", "open") or any(o.visit == visit.id for o in state.ledger):
        return None
    if visit.kind == "ask":
        return take(library, visit, outcome)
    return next(_serves(library, visit, outcome), None)


def _first_aimed(state: State, library: Library, world: World, aims: tuple[Aim, ...]) -> Command | None:
    """The move toward the first aim that has one now, or None to leave the choice to the diligent player."""
    for beat, aim in aims:
        visit = world.content.visit_by_id.get(beat)
        command = _toward(state, library, world, visit, aim) if visit is not None else None
        if command is not None:
            return command
    return None


def calls_owed(state: State, world: World, aims: tuple[Aim, ...]) -> int:
    """How many aimed call-backs the run has still to make: a beat whose reply owes a calling back, aimed at the calling's
    outcome (not at the pick that owes it) and not yet recorded."""
    done = set(state.results)
    return sum(1 for beat, aim in aims if not leaves_alone_after(aim) and aim not in ("left", DECLINED) and (beat, aim) not in done
               and (v := world.content.visit_by_id.get(beat)) is not None and aim not in v.on_outcome
               and any(r.calls is not None for r in v.on_outcome.values()))


def _spares_years(state: State, world: World, aims: tuple[Aim, ...], command: Command) -> bool:
    """`command`, a keeping or calling back the aims don't name, leaves room for the aimed call-backs still to make:
    the years it costs would otherwise leave a call-back short of them, and the walk comes first."""
    if not isinstance(command, Thread | CallBack) or any(command.visit == b for b, _ in aims):
        return True
    owed = calls_owed(state, world, aims)
    room = room_after_next(state, world)
    return owed == 0 or room is not None and room >= owed


def short_of_years(state: State, world: World, command: Command) -> Declined | None:
    """In place of `command` when it promises a keeping or a calling back and the keepings and callings back then owed
    outnumber those the years pay for before the last: a decline of it; None to let `command` stand."""
    if not isinstance(command, Serve | Choose):
        return None
    try:
        after = apply(state, command, world)
    except Refused:
        return None
    kind = promised_kind(state, after, command.visit)
    owed = sum(o.works is not None or o.calls is not None for o in after.ledger)
    room = room_after_next(state, world)
    return Declined(command.visit, Why.YEARS, kind) if kind in ("works", "calls") and owed > (
        0 if room is None else room + 1) else None


def within_years(player: Player) -> Player:
    """`player`, declining at the counter a keeping or calling back it could not then pay for (`short_of_years`): a policy
    that never walks promises no working it would end the slot on."""
    def chooser(state: State, library: Library, world: World, rng: random.Random) -> Command:
        command = player(state, library, world, rng)
        return short_of_years(state, world, command) or command
    return chooser


def steered(aims: tuple[Aim, ...], waits: bool = False, walks: bool = True, delays: bool = False) -> Player:
    """A player that plays each aimed beat into its state and otherwise plays as `diligent` does. It never waits, since
    a wait lets an aimed beat go unplayed, unless `waits`. Unless `walks`, it also never takes a working that brings the
    years to the limit: the walk into the marsh at dawn leaves no later beat to come. With `delays`, it sets a held remedy aside for a
    commission only on its due day (`working_player`)."""
    avoid = frozenset(a for a, s in aims if leaves_alone_after(s))
    last: list[tuple[State, World, Library, Command | None]] = []

    def aimed(state: State, library: Library, world: World) -> Command | None:
        """The first aim's move now, kept for the state asked about last: it draws nothing from the run's `rng`, and a
        step asks the same state once per retry."""
        if not last or last[0][0] is not state or last[0][1] is not world or last[0][2] is not library:
            last[:] = [(state, world, library, _first_aimed(state, library, world, aims))]
        return last[0][3]

    def player(state: State, library: Library, world: World, rng: random.Random) -> Command:
        command = aimed(state, library, world)
        if command is not None:
            return command
        command = working_player(state, library, world, rng, obliging=False, avoid=avoid, delays=delays)
        if isinstance(command, WaitFor) and not waits or (
                not walks and isinstance(command, Thread | Renew | CallBack) and takes_last_years(state, world)) or (
                not _spares_years(state, world, aims, command)):
            return EndSlot()
        return command

    return player


def stocking(player: Player) -> Player:
    """`player`, except that where it would end a day slot it first makes a recipe not yet made, if one can be made or
    sourced: the forgettings spend memories, and a shop that made little has none."""
    def stocked(state: State, library: Library, world: World, rng: random.Random) -> Command:
        command = player(state, library, world, rng)
        if isinstance(command, EndSlot) and state.slot is not Slot.NIGHT:
            fresh = [r for r in known_recipes(state, world) if r.id not in dict(state.made) and not stopped(world, r)]
            return (_memory(state, world, fresh) if fresh else None) or command
        return command

    return stocked


def pinned(player: Player, aims: tuple[Aim, ...]) -> Player:
    """`player`, except that each aimed beat is played into its state as `steered` plays it. Everything else is the
    player's own choice: a test that rides on a story pick names it here instead of on the seed's random stream, and
    still runs the policy it tests. `player` is asked at every step, so its draws from the run's `rng` are the ones it
    makes unpinned and the rest of the run plays as it does for the seed."""
    def chooser(state: State, library: Library, world: World, rng: random.Random) -> Command:
        own = player(state, library, world, rng)
        for beat, aim in aims:
            visit = next((v for v in world.content.visits if v.id == beat), None)
            command = _toward(state, library, world, visit, aim) if visit is not None else None
            if command is not None:
                return command
        return own

    return chooser


def asking(player: Player, sourcing: str) -> Player:
    """`player`, except that whenever `sourcing` comes (its villager at the counter, for a forage) it is asked for: the
    shop makes the first of its wants it holds none of, then asks, unless it is already on its way. The run is the
    player's own otherwise."""
    def chooser(state: State, library: Library, world: World, rng: random.Random) -> Command:
        own = player(state, library, world, rng)
        offer = next((o for o in offers(state, world) if o.sourcing.id == sourcing), None)
        if offer is None or any(c.sourcing == sourcing for c in state.coming):
            return own
        if offer.refused is None:
            return Source(sourcing)
        wants = set(offer.sourcing.wants)
        return next((Make(r.id) for r in makeable(state, world) if r.makes in wants), own) if offer.refused == "not_in_stock" else own

    return chooser


def setting_aside(player: Player) -> Player:
    """`player`, except that a remedy it holds for a commission that owes it is set aside for that commission as soon as
    one can be: the run is the player's own otherwise."""
    def chooser(state: State, library: Library, world: World, rng: random.Random) -> Command:
        own = player(state, library, world, rng)
        owing = next((o for o in state.ledger if o.owes is not None and not o.set_aside and state.held(o.owes) > 0), None)
        return own if owing is None else SetAside(owing.visit)

    return chooser


def once_per_state(player: Player) -> Player:
    """`player`, asked once per state: the run asks again for each retry, and the steered player's answer for a state
    never changes, so the same command comes back for the cost of one ask."""
    last: list[tuple[State, Command]] = []

    def asked(state: State, library: Library, world: World, rng: random.Random) -> Command:
        if not last or last[0][0] is not state:
            last[:] = [(state, player(state, library, world, rng))]
        return last[0][1]

    return asked
