"""How an ending acknowledges what the player did, then ends (docs/decisions/endings.md, "The ending acknowledges what
the player did, then ends").

The endings content's `close` (`content.Close`) comes before each ending's closing (`EndingType.closing`, its last image
in each version): in its slot the close's chosen scenes are put ahead of the first closing scene there (`with_close`).
Each group plays the first of its scenes whose `when` holds, unless the ending reached is in its `skip`; every finale
group that plays comes, then the pool groups that play, in data order, up to `most`. Once an ending is fixed nothing
its `when`s read moves, so the choice is the same at every look.

The ending's last slot is the one holding its closing scenes (the marsh's, the walk's morning). Once that slot is past,
or its beats are all behind, play is over (`over`): every command is refused (`endings/after.py`) and the page shows
the end card (`card_line`), titled with the ending's `name`."""

from ..content import Content, EndingType
from ..day import ORDER, Slot
from ..passing.beat_state import holds, when_of
from ..standing.costs import walk_day
from ..state import State
from ..world import World


def _ending(world: World, ending_id: str) -> EndingType | None:
    endings = world.content.endings
    return None if endings is None else next((e for e in endings.endings if e.id == ending_id), None)


def _first(state: State, world: World, scenes: tuple[str, ...]) -> str | None:
    return next((s for s in scenes if holds(state, world, when_of(world, s))), None)


def chosen(state: State, world: World, ending_id: str) -> tuple[str, ...]:
    """The close's scenes that come in ending `ending_id`, in order: each finale group's that plays, then the first
    `most` pool groups' that play."""
    endings = world.content.endings
    close = None if endings is None else endings.close
    if close is None:
        return ()
    finale = [_first(state, world, g.scenes) for g in close.finale if ending_id not in g.skip]
    pool = [x for g in close.pool if ending_id not in g.skip and (x := _first(state, world, g.scenes)) is not None]
    return (*(x for x in finale if x is not None), *pool[:close.most])


def with_close(state: State, world: World, beats: tuple[str, ...], ending_id: str) -> tuple[str, ...]:
    """`beats`, a slot's, with the close ahead of the first of ending `ending_id`'s closing scenes among them; `beats`
    unchanged when none is there."""
    ending = _ending(world, ending_id)
    if ending is None or not ending.closing:
        return beats
    at = next((i for i, b in enumerate(beats) if b in ending.closing), None)
    return beats if at is None else (*beats[:at], *chosen(state, world, ending_id), *beats[at:])


def close_scenes(content: Content) -> frozenset[str]:
    """Every scene a close group names: placed by `with_close`, never by the days."""
    close = None if content.endings is None else content.endings.close
    return frozenset() if close is None else frozenset(s for g in (*close.finale, *close.pool) for s in g.scenes)


def last_slot(state: State, world: World, ending: EndingType) -> tuple[int, Slot] | None:
    """Where ending `ending` closes: the walk's morning for the marsh, else the played slot holding its closing scenes;
    None when neither is known."""
    if ending.kind == "marsh":
        day = walk_day(state, world)
        return None if day is None else (day, Slot.MORNING)
    return next(((d.day, slot) for d in world.content.days.played for slot, beats in d.beats.items()
                 if any(b in ending.closing for b in beats)), None)


def over(state: State, world: World) -> bool:
    """Play has ended: the ending is fixed and its last slot is past, or reached with nothing left at the counter."""
    from ..counter.order import counter  # the counter's order reads what the days bring, which reads this module

    ending = None if state.ending is None else _ending(world, state.ending.id)
    last = None if ending is None else last_slot(state, world, ending)
    if last is None:
        return False
    here, end = (state.day, ORDER.index(state.slot)), (last[0], ORDER.index(last[1]))
    return here > end or (here == end and counter(state, world) is None)


def card_line(state: State, world: World) -> tuple[str, str] | None:
    """The end card once play is over: the ending's name and the first of its card lines whose `when` holds."""
    ending = None if state.ending is None else _ending(world, state.ending.id)
    if ending is None or not over(state, world):
        return None
    line = next((c.line for c in ending.end_card if holds(state, world, c.when)), None)
    return None if line is None or ending.name is None else (ending.name, line)
