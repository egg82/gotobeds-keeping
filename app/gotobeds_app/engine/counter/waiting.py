"""An unannounced visit that waits (`Visit.waits_until`; docs/decisions/trust.md, "A way's page shows when it can no
longer be finished"): until it has come, it is one of its slot's beats on each played day after its own, through its
last day, and comes to the counter there as soon as its `when` holds, as on its own day. Lettice's two cups wait on her
trust being close from day 120 through day 276, so a Lettice who comes to trust the shop late is still asked.

It has come once it stands any way but `"unmet"` (`passing/stood.py`, `standing`), so it is never asked twice; a second
chance (`Visit.second_chance_of`) is apart from this and keeps its own rules."""

from ..content import Content
from ..day import ORDER, Slot
from ..passing.kept import Kept
from ..passing.stood import standing
from ..state import State
from ..world import World

_waiting = Kept[None, tuple[tuple[str, int, Slot, int], ...]]()


def _index(content: Content) -> tuple[tuple[str, int, Slot, int], ...]:
    """(visit, its own day, its slot, its last day) for every waiting visit placed on a played day."""
    kept = _waiting.of(content)
    found = kept.get(None)
    if found is None:
        own = {b: (d.day, slot) for d in content.days.played for slot in ORDER for b in d.beats[slot]}
        found = tuple((v.id, *own[v.id], v.waits_until) for v in content.visits
                      if v.waits_until is not None and v.id in own)
        kept[None] = found
    return found


def waiting(state: State, world: World, day: int, slot: Slot) -> tuple[str, ...]:
    """The waiting visits that are beats of `slot` on played day `day`: placed in that slot on an earlier day, waiting
    through `day`, and not yet come."""
    if day not in world.content.played_by_day:
        return ()
    return tuple(v for v, own, at, last in _index(world.content)
                 if at is slot and own < day <= last and standing(state, v) == "unmet")


def waits_on(state: State, world: World, beat: str) -> tuple[tuple[int, int], ...]:
    """The later played days and slot index, from the player's slot on, where waiting visit `beat` is still a beat, in
    order; empty when it does not wait, has come, or its last day is behind. What looks ahead (`passing/reach.py`) takes
    the first as where it comes and the last as the latest it can, which gives whatever it waits on the most time."""
    entry = next((e for e in _index(world.content) if e[0] == beat), None)
    if entry is None or standing(state, beat) != "unmet":
        return ()
    _, own, slot, last = entry
    here = (state.day, ORDER.index(state.slot))
    return tuple(p for d in world.content.days.played
                 if own < d.day <= last and (p := (d.day, ORDER.index(slot))) >= here)
