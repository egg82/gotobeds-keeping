"""Who the shopkeeper has met at the counter in this save (docs/systems.md, "Commands"): the villager of every visit and
the cast of every scene that has reached the counter and gone behind the player, by a recorded result or a commission on
the ledger. A beat the slot or the day ending took before it reached the counter (`State.passed`) meets no one, unless
work with it was done since: a diagnosis served, or a result other than going unseen. Derived from the state, never
stored, so replay gives the same answer. A villager not yet met has their account-book page opened beside them when
they first come to the counter."""

from ..content import Content
from ..state import State

UNMET = frozenset({"left", "seen", "none"})
"""The results a beat records without anyone having been at the counter for it."""


def _reached(state: State, beat: str) -> bool:
    return (beat not in state.passed or any(v == beat for v, _, _ in state.diagnosed)
            or any(b == beat and r not in UNMET for b, r in state.results))


def met(state: State, content: Content) -> frozenset[str]:
    gone = {beat for beat, _ in state.results} | {o.visit for o in state.ledger}
    here = {beat for beat in gone if _reached(state, beat)}
    people = {v.villager for v in content.visits if v.id in here}
    for scene in content.scenes:
        if scene.id in here:
            people.update(scene.cast)
    return frozenset(people)
