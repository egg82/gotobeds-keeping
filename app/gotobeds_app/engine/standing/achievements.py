"""Which of the shelf's jars a save has earned (docs/decisions/account.md, "Achievements belong to the account, not the
save"). Derived from the save, never stored here: the API records what it returns on the account after each command, and
an account keeps a jar once any of its saves earned it. Each kind of `earned_by` reads a derivation other systems own
(`content/kinds/achievements.py` lists them)."""

from ..content import Achievement
from ..marsh.saltcote import saltcote_counted
from ..state import State
from ..world import World
from .blank_list import list_names
from .pages import finishing_piece


def _way(state: State, world: World, patron: str) -> bool:
    end = finishing_piece(world, patron)
    return end is not None and any(x == end.id for x, _ in state.learned)


def _named(state: State, world: World, patron: str) -> bool:
    return any(patron in ("any", n.patron) for n in list_names(state, world))


def _saltcote(state: State, world: World, _: str) -> bool:
    law, counted = world.content.saltcote, saltcote_counted(state, world)
    return law is not None and counted is not None and counted != law.always


def _working(state: State, world: World, kind: str) -> bool:
    return any(k == kind for _, k in state.workings)


def _met(state: State, world: World, meets: str) -> bool:
    visits = {v.id: v for v in world.content.visits}
    for beat, result in state.results:
        reply = visits[beat].on_outcome.get(result) if beat in visits else None
        if reply is not None and reply.meets == meets:
            return True
    return False


def _ending(state: State, world: World, ending: str) -> bool:
    return state.ending is not None and state.ending.id == ending


_TESTS = {"way": _way, "named": _named, "saltcote": _saltcote, "working": _working, "met": _met, "ending": _ending}


def has_earned(state: State, world: World, achievement: Achievement) -> bool:
    return _TESTS[achievement.by](state, world, achievement.of)


def earned(state: State, world: World) -> tuple[str, ...]:
    """The ids of every achievement `state` has earned, in content order."""
    return tuple(a.id for a in world.content.achievements if has_earned(state, world, a))
