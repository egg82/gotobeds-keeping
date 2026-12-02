"""A steered player: the `diligent` player, except that each aimed beat is played into the state it aims at (an outcome
id, `"none"`, `"left"`, `"declined"`, `"traded"`, `"seen"`, `"open"` or `"owed"`; `engine.standing`), and it never
waits."""

import random
from collections.abc import Iterator

from gotobeds_app.content import Library
from gotobeds_app.engine import (
    DECLINED, TRADE_HOURS, CallBack, Choose, Command, Decline, EndSlot, Next, Renew, Reply, Serve, State, Thread, Trade, Visit,
    WaitFor, World, counter, standing, takes_last_years,
)

from ..players import Player, working_player
from .terms import PREFIX, toward_terms

Aim = tuple[str, str]
"""(beat id, the state to play it into)."""

LEAVE_ALONE = frozenset({"none", "open", "owed"})
"""Aims reached by not finishing the beat: once it stands so, nothing touches it again."""


def _ends(library: Library, outcome: str, reply: Reply | None) -> set[str]:
    """What a serve ending in `outcome` can leave its visit's result as: the outcome, or, when its reply owes a ring,
    each result the ring's threading records once it holds, or, when it owes a releasing, the result that records."""
    ring = None if reply is None or reply.works is None else next(
        (r for r in library.content.rings if r.id == reply.works), None)
    keeping = None if ring is None or ring.threading is None else library.threadings.get(ring.threading)
    release = None if reply is None or reply.releases is None else library.unthreadings.get(reply.releases)
    return {outcome, *(keeping.holds.values() if keeping is not None else ()),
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
            if (outcome in _ends(library, o, reply)) if outcome is not None else owes:
                yield Serve(visit.id, condition, r)


def _toward(state: State, library: Library, world: World, visit: Visit, aim: str) -> Command | None:
    """The command that moves `visit` toward `aim` now, or None to leave the choice to the diligent player."""
    if aim.startswith(PREFIX):
        return toward_terms(state, library, world, visit, aim.removeprefix(PREFIX))
    at_counter = counter(state, world) == visit.id
    now = standing(state, visit.id)
    if aim == DECLINED:
        return Decline(visit.id) if now in ("unmet", "open") and (at_counter or now == "open") else None
    if visit.kind == "trade":
        return (Trade(visit.id) if aim == "traded" and state.hours_left >= TRADE_HOURS else Next()) if at_counter else None
    if visit.kind == "ask":
        if not at_counter or any(o.visit == visit.id for o in state.ledger):
            return None
        pick = aim if aim in visit.on_outcome else visit.picks[0].outcome
        return Next() if aim == "left" else Choose(visit.id, pick)
    if now not in ("unmet", "open") or (now == "unmet" and not at_counter):
        return None
    if aim in ("none", "open", "left"):
        return Next() if at_counter else None
    return next(_serves(library, visit, None if aim == "owed" else aim), None)


def steered(aims: tuple[Aim, ...], waits: bool = False, walks: bool = True) -> Player:
    """A player that plays each aimed beat into its state and otherwise plays as `diligent` does. It never waits, since
    a wait lets an aimed beat go unplayed, unless `waits`. Unless `walks`, it also never takes a working that brings the
    years to the limit: the walk into the marsh at dawn leaves no later beat to come."""
    avoid = frozenset(a for a, s in aims if s in LEAVE_ALONE)

    def player(state: State, library: Library, world: World, rng: random.Random) -> Command:
        for beat, aim in aims:
            visit = next((v for v in world.content.visits if v.id == beat), None)
            command = _toward(state, library, world, visit, aim) if visit is not None else None
            if command is not None:
                return command
        command = working_player(state, library, world, rng, obliging=False, avoid=avoid)
        if isinstance(command, WaitFor) and not waits or (
                not walks and isinstance(command, Thread | Renew | CallBack) and takes_last_years(state)):
            return EndSlot()
        return command

    return player


def once_per_state(player: Player) -> Player:
    """`player`, asked once per state: the run asks again for each retry, and the steered player's answer for a state
    never changes, so the same command comes back for the cost of one ask."""
    last: list[tuple[State, Command]] = []

    def asked(state: State, library: Library, world: World, rng: random.Random) -> Command:
        if not last or last[0][0] is not state:
            last[:] = [(state, player(state, library, world, rng))]
        return last[0][1]

    return asked
