"""Who the shopkeeper has met at the counter in this save (docs/systems.md, "Commands"): the villager of every visit and
the cast of every scene that has reached the counter and gone behind the player, by a recorded result or a commission on
the ledger, and each villager who came as an ordinary customer and was let go (`State.customers`). A beat the slot or the day ending took before it reached the counter (`State.passed`) meets no one, unless
work with it was done since: a diagnosis served, or a result other than going unseen. Derived from the state, never
stored, so replay gives the same answer. A villager not yet met arrives before the beat that first brings them to the
counter: their `arrival` lines are read first (`arriving`)."""

from ..content import Content
from ..state import State

UNMET = frozenset({"left", "seen", "none"})
"""The results a beat records without anyone having been at the counter for it."""


def _reached(state: State, beat: str) -> bool:
    return (beat not in state.passed or any(v == beat for v, _, _ in state.diagnosed)
            or any(b == beat and r not in UNMET for b, r in state.results))


def shown(state: State) -> frozenset[str]:
    """The beats that have reached the counter and gone behind the player: what a grimoire entry learned by `Shown`
    keys on."""
    gone = {beat for beat, _ in state.results} | {o.visit for o in state.ledger}
    return frozenset(beat for beat in gone if _reached(state, beat))


def met(state: State, content: Content) -> frozenset[str]:
    here = shown(state)
    people = {v.villager for v in content.visits if v.id in here} | set(state.customers)
    for scene in content.scenes:
        if scene.id in here:
            people.update(scene.cast)
    return frozenset(people)


def arriving(state: State, content: Content, who: tuple[str, ...]) -> tuple[str, ...]:
    """The arrival line ids of each of `who` not yet met, in `who` order: read before the beat's own lines."""
    gone = met(state, content)
    arrivals = {v.id: v.arrival for v in content.villagers}
    return tuple(x for v in who if v not in gone for x in arrivals.get(v, ()))
