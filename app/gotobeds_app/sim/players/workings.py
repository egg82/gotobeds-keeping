"""The night's workings a seeded player may try: each owed threading, releasing, calling back and forgetting, and each
slack ring's renewal, with the charm lists, plans and bottles to try for them."""

from functools import cache

from gotobeds_app.content import Library
from gotobeds_app.content.unthreadings import hanging
from gotobeds_app.engine import (
    Burn, CallBack, ReleaseWork, Refused, Renew, State, Thread, Unthread, World, apply, call_work, forget_work, night_work,
    release_work, renewals,
)
from gotobeds_app.minigames import bottle, forget, ring
from gotobeds_app.minigames.ring import unthread


_TRIED: dict[tuple[int, bool], tuple[ring.Case, list[tuple[str, ...]]]] = {}


def _tried(library: Library, threading: str, holding_only: bool) -> list[tuple[str, ...]]:
    """A threading's charm lists, winners first. A case is unhashable and the player asks about it every step, so the
    answer is kept by the case's identity."""
    case = library.threadings[threading]
    kept = _TRIED.get((id(case), holding_only))
    if kept is None or kept[0] is not case:
        extra: tuple[ring.Ring, ...] = () if holding_only else ring.rings(case)
        kept = (case, [r.charms for r in dict.fromkeys((*ring.winners(case), *extra))])
        _TRIED[(id(case), holding_only)] = kept
    return list(kept[1])


def _plans(library: Library, work: ReleaseWork, winning_only: bool) -> list[tuple[str, ...]]:
    return list(_ordered_plans(hanging(library.unthreadings[work.release].case, work.off, work.settled), winning_only))


def _burns(case: forget.Case, winning_only: bool) -> tuple[forget.Plan, ...]:
    """A forgetting's winning plans first, then (unless `winning_only`) every other."""
    return tuple(dict.fromkeys((*forget.winners(case), *(() if winning_only else forget.plans(case)))))


@cache
def _ordered_plans(case: unthread.Case, winning_only: bool) -> tuple[tuple[str, ...], ...]:
    """The winning plans first, then (unless `winning_only`) every other: a releasing's plans are asked for at every
    step of a night it is owed, and a nine-charm ring has thousands."""
    every = unthread.plans(case)
    won = tuple(p for p in every if unthread.reading(case, unthread.Plan(p)).status == "released")
    return tuple(dict.fromkeys((*won, *(() if winning_only else every))))


type Working = Thread | Renew | Unthread | CallBack | Burn


_threads_of: list[tuple[State, World, bool, tuple[Working, ...]]] = []


def threads(state: State, library: Library, world: World, holding_only: bool) -> list[Working]:
    """A `Thread` per ring of each night's work listed, then an `Unthread` per plan of each releasing listed (the one
    tap alone for a releasing that plays in one tap), then a
    `CallBack` per bottle of each calling back listed, then a `Burn` per plan of each forgetting listed, then a `Renew`
    of each slack ring listed: the ones that hold, release, call or forget first, or only those. Worked out
    once for the state and `holding_only` asked about last, as `waits` is."""
    if _threads_of and _threads_of[0][0] is state and _threads_of[0][1] is world and _threads_of[0][2] == holding_only:
        return list(_threads_of[0][3])
    out = _working(state, library, world, holding_only)
    _threads_of[:] = [(state, world, holding_only, tuple(out))]
    return out


def _unpaid(state: State, world: World, burn: Burn) -> bool:
    """`burn` would burn more herbs than the shop has recipes made to pay memories with."""
    try:
        apply(state, burn, world)
    except Refused as refused:
        return refused.reason == "too_few_memories"
    return False


def _working(state: State, library: Library, world: World, holding_only: bool) -> list[Working]:
    out: list[Working] = []
    for work in night_work(state, world):
        out += [Thread(work.visit, c) for c in _tried(library, work.threading, holding_only)]
    for release in release_work(state, world):
        out += ([Unthread(release.visit, ())] if release.one_tap
                else [Unthread(release.visit, p) for p in _plans(library, release, holding_only)])
    for calling in call_work(state, world):
        case = library.callings[calling.calling].case
        tried = bottle.winners(case) if holding_only else (*bottle.winners(case), *bottle.bottles(case))
        out += [CallBack(calling.visit, b) for b in dict.fromkeys(tried)]
    for burning in forget_work(state, world):
        out += [b for p in _burns(library.forgettings[burning.forgetting], holding_only)
                if not _unpaid(state, world, b := Burn(burning.visit, p.light or "", p.wet, p.cut))]
    for renewal in renewals(state, world):
        out.append(Renew(renewal.ring))
    return out
