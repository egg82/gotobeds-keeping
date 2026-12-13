"""Whether everyone else is all right (story bible, Story tab, "Everyone else is all right"): no keeping, calling back or
forgetting was ever worked, and each patron's fate is met. A fate is the patron letting go, which is their name written
on Ebba's list (docs/decisions/marsh.md, "A name on Ebba's list is written once, and the water mark moves";
`standing/blank_list.py`): it is met once any of that patron's list entries is written, except those its row names in
`Fate.not_by`, which write the name for every other reader without meeting this ending. Each entry's `learned` is what
can meet a fate, so the row keeps no copy of the visits. `fate_written` is the one reading of a fate: the rule here and
every `when` on `fate` (`fate_holds`) use it."""

from ..content import Content, Entry
from ..content.model_endings import Fate
from ..content.model_when import When
from ..state import State
from ..world import World

# A renewal pays as a keeping on purpose: docs/decisions/endings.md, "The patron who trusts you most picks the ending".
NOT_REMEDIES = ("keeping", "calling_back", "forgetting")
"""Kinds of working that cause harm rather than undo it: any one of them rules the ending out."""

UNMET = "unmet"
"""What a `when` on a fate names for no entry that meets it written yet."""


def fates(world: World) -> tuple[Fate, ...]:
    """Every patron's fate, from Everyone else is all right's row; empty when the content has no such ending."""
    endings = world.content.endings
    row = None if endings is None else endings.of_kind("everyone_else")
    return () if row is None else row.fates


def meeting(content: Content, fate: Fate) -> tuple[Entry, ...]:
    """The list entries that meet `fate`, in data order: those about its patron's line, apart from `not_by`."""
    return tuple(e for e in content.grimoire.entries if e.about == ("list", fate.patron) and e.id not in fate.not_by)


def fate_entries(world: World, patron: str) -> tuple[Entry, ...]:
    """The list entries that meet `patron`'s fate; empty for a patron with no fate."""
    fate = next((f for f in fates(world) if f.patron == patron), None)
    return () if fate is None else meeting(world.content, fate)


def fate_routes(world: World, patron: str) -> tuple[When, ...]:
    """The `learned` of each entry that meets `patron`'s fate: any one of them holding writes it."""
    return tuple(e.learned for e in fate_entries(world, patron) if isinstance(e.learned, When))


def fate_written(state: State, world: World, patron: str) -> tuple[str, ...]:
    """The entries meeting `patron`'s fate that are written, in the order written: met once there is one."""
    meets = {e.id for e in fate_entries(world, patron)}
    return tuple(x for x, _ in state.learned if x in meets)


def fate_holds(state: State, world: World, patron: str, states: tuple[str, ...]) -> bool:
    """A `when` on `patron`'s fate naming `states` holds: one of the entries it names is written, or it names `UNMET`
    and none that meets the fate is. Written once, an entry stays written, so a named entry is a settled state."""
    written = fate_written(state, world, patron)
    return bool(set(written) & set(states)) or (not written and UNMET in states)


def fixed_everything(state: State, world: World) -> bool:
    """No harmful working was done, and every patron's fate stands met."""
    if any(kind in NOT_REMEDIES for _, kind in state.workings):
        return False
    return all(fate_written(state, world, f.patron) for f in fates(world))
