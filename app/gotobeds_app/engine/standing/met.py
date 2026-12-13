"""Who the shopkeeper has met at the counter in this save (docs/systems/engine.md, "Commands"): `State.met`, written wherever a
beat of a villager's reaches the counter (a visit's villager, a scene's cast) and goes or is acted on. A beat the slot or
the day ending took before it reached the counter (`State.passed`) meets no one. A villager not yet met arrives before the
beat that first brings them to the counter: their `arrival` lines are read first (`arriving`), unless that beat opens on
its own entrance, a line that `enters`.

`shown` is a different question: which beats have reached the counter, what a grimoire entry learned by `Shown` keys on."""

from ..content import Content
from ..state import State

UNMET = frozenset({"left", "seen", "none"})
"""The results a beat records without anyone having been at the counter for it."""


def shown(state: State) -> frozenset[str]:
    """The beats that have reached the counter and gone behind the player: what a grimoire entry learned by `Shown`
    keys on. A beat let go before the counter (`passed`) still counts once it was diagnosed or recorded a result
    someone was at the counter for."""
    gone = {beat for beat, _ in state.results} | {o.visit for o in state.ledger}
    passed = set(state.passed)
    reached = {v for v, _, _ in state.diagnosed} | {b for b, r in state.results if r not in UNMET}
    return frozenset(beat for beat in gone if beat not in passed or beat in reached)


def met(state: State) -> frozenset[str]:
    return frozenset(state.met)


def arriving(state: State, content: Content, who: tuple[str, ...], own: tuple[str, ...]) -> tuple[str, ...]:
    """The arrival line ids of each of `who` not yet met, in `who` order: read before the beat's own lines `own`. None when
    `own` opens on a line that `enters`: that line is the entrance, and the beat going meets `who`, so the arrival never
    comes later."""
    if own and content.line_by_id[own[0]].enters:
        return ()
    gone = met(state)
    arrivals = {v.id: v.arrival for v in content.villagers}
    return tuple(x for v in who if v not in gone for x in arrivals.get(v, ()))
