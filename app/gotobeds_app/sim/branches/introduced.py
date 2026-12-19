"""The shop's introductions come in time (docs/decisions/teaching.md, "Every mechanic is pointed at once, the first time
it is needed"): a player with the switch on, who does each step as it comes, makes a want once it can and never waits
(so every early day is played), plays the first days twice: once deciding the rest as the `diligent` player does
(Bryony's tea is a commission on the wall from the first morning), once as the `obliging` one (the back room's first
night). It fails when a command needs a control or mechanic whose step is not yet done (`NEEDS`), and when a state's
only ways forward are controls still greyed that no step lights now.

The needs are the commands that use each thing, read from the command and the state before it, never from the step's
own `when`, so a step whose moment is placed too late goes red here. A step with no need (`None`) is pointed at but never
required: the grimoire and the window are read, never used by a command, so each is introduced at a free quiet moment
or at its first tap (design ruling on #413)."""

import random
from collections.abc import Callable

from gotobeds_app.content import Library
from gotobeds_app.engine import (
    Burn, CallBack, Command, EndSlot, FindClue, Introduce, Make, Name, Next, Refused, Renew, Serve, SetAside, State, StayUp, Thread,
    Unthread, WaitFor, World, apply, blocked_wait, call_work, counter, forget_work, greyed, introduction_step, makeable, new_game, night_work,
    release_work, renewals, slot_done, sourceable,
)
from gotobeds_app.minigames.diagnosis import winners

from ..players import Player, diligent_player, obliging_player
from ..run import Failure, play
from ..violation import INTRO_GREYED, INTRO_LATE, Violation

DAYS = 11
"""Played to the dawn of this day: the first back-room night comes on day 10."""

Need = Callable[[State, State, Command, World], bool]


def _wanted(state: State, world: World) -> set[str]:
    return {w.wants.recipe for w in world.content.scenes if w.id in state.wants and w.wants is not None}


def _offered(before: State, command: Command, world: World) -> bool:
    wait = blocked_wait(before, world)
    return isinstance(command, WaitFor) and wait is not None and wait.id == command.target


NEEDS: dict[str, Need | None] = {
    "wall_notes": lambda b, a, c, w: {o.visit for o in b.ledger} - {o.visit for o in a.ledger} != set() or bool(set(b.wants) - set(a.wants)),
    "waits": lambda b, a, c, w: _offered(b, c, w),
    "make_want": lambda b, a, c, w: isinstance(c, Make) and c.recipe in _wanted(b, w),
    "make_by_day": None,
    "back_room": lambda b, a, c, w: isinstance(c, (Thread, Unthread, CallBack, Burn, Renew)),
    "stay_up": lambda b, a, c, w: isinstance(c, StayUp),
    "grimoire": None,
    "calendar": lambda b, a, c, w: isinstance(c, WaitFor) and not _offered(b, c, w),
    "window": None,
    "end": lambda b, a, c, w: isinstance(c, EndSlot) and not slot_done(b, w),
    "shelves": lambda b, a, c, w: isinstance(c, FindClue),
    "slot_passes": lambda b, a, c, w: isinstance(c, EndSlot) and slot_done(b, w),
}
"""What needs each step done first, by step id; `test_introduced.py` holds the keys to the content's."""


def introducing(base: Player) -> Player:
    """Names the save with the switch on, does the step now if there is one, makes a want it can once the counter is
    clear (as a player busy with a visitor would), else plays as `base` does, ending the slot where it would wait."""
    def player(state: State, library: Library, world: World, rng: random.Random) -> Command:
        return _introducing(base, state, library, world, rng)
    return player


PLAYERS: dict[str, Player] = {"introduced_diligent": introducing(diligent_player), "introduced_obliging": introducing(obliging_player)}


def _introducing(base: Player, state: State, library: Library, world: World, rng: random.Random) -> Command:
    if state.turn == 0 and state.name is None:
        return Name("Tester", "she", True)
    now = introduction_step(state, world)
    if now is not None:
        return Introduce(now.id)
    want = next((r for r in makeable(state, world) if r.id in _wanted(state, world)), None)
    beat = counter(state, world)
    if want is not None and beat is None:
        return Make(want.id)
    command = base(state, library, world, rng)
    if beat is not None and isinstance(command, Make) and command.recipe in _wanted(state, world):
        return _see_to(beat, library, world, rng)
    return EndSlot() if isinstance(command, WaitFor) else command


def _see_to(beat: str, library: Library, world: World, rng: random.Random) -> Command:
    """The visitor at the counter seen to before the want is made: a diagnosis served with a winning answer, anyone else
    let go."""
    visit = world.content.visit_by_id.get(beat)
    case = None if visit is None or visit.kind != "diagnosis" else library.cases.get(visit.case or "")
    if case is None:
        return Next()
    answer = rng.choice(winners(case))
    return Serve(beat, answer.condition, answer.remedy)


def _asidable(state: State, visit: str, world: World) -> bool:
    """The note of `visit` on the wall offers "Set one aside", as its view decides it (`asidable`)."""
    try:
        apply(state, SetAside(visit), world)
    except Refused:
        return False
    return True


def ways(state: State, world: World) -> dict[str, bool]:
    """Each way forward from `state` by the control it goes through, and whether it is there now."""
    night = bool(night_work(state, world) or release_work(state, world) or call_work(state, world)
                 or forget_work(state, world) or renewals(state, world))
    return {"step": introduction_step(state, world) is not None, "visitor": counter(state, world) is not None, "end_done_slot": slot_done(state, world),
            "wait_offer": blocked_wait(state, world) is not None, "open_mortar": bool(makeable(state, world)),
            "open_supplies": bool(sourceable(state, world)), "to_back_room": night,
            "set_aside": any(_asidable(state, o.visit, world) for o in state.ledger if o.owes is not None), "end_slot": True}


def _blocked(state: State, world: World) -> str | None:
    """The greyed controls, when every way forward goes through one that no step lights now; None otherwise."""
    now = introduction_step(state, world)
    grey = {g.points_at for g in greyed(state, world)}
    grey |= {"end_done_slot"} if "end_slot" in grey else set()  # the bar has one End, whichever step points at it
    grey -= {now.points_at} if now is not None else set()
    open_ways = [k for k, there in ways(state, world).items() if there]
    return None if any(k not in grey for k in open_ways) else ",".join(open_ways)


def _late(before: State, after: State, command: Command, world: World) -> list[str]:
    done = {i for i, *_ in before.introduced}
    return [k for k, need in NEEDS.items() if need is not None and k not in done and need(before, after, command, world)]


def check_introductions(library: Library, seed: int = 1, day: int = DAYS) -> tuple[Failure, ...]:
    """Plays `seed` with each introducing player to `day`: a violation for each thing needed before its step was done,
    and for each state whose only ways forward are greyed."""
    return tuple(f for name, player in PLAYERS.items() for f in _check(library, seed, day, name, player))


def _check(library: Library, seed: int, day: int, name: str, player: Player) -> tuple[Failure, ...]:
    world = library.world()
    run = play(library, seed, name, day, using=player, checked=False)
    found: list[Violation] = list(f.violation for f in run.failures)
    state = new_game(seed, world)
    for command in run.log:
        after = apply(state, command, world)
        where = f"day {state.day} {state.slot.value}"
        found += [Violation(INTRO_LATE, f"{k} needed on {where} before it was introduced") for k in _late(state, after, command, world)]
        grey = _blocked(state, world)
        if grey is not None:
            found.append(Violation(INTRO_GREYED, f"on {where} the only ways forward are greyed: {grey}"))
        state = after
    return tuple(Failure(seed, name, v, run.log) for v in found)
