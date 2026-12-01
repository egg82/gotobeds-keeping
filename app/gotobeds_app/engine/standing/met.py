"""Who the shopkeeper has met at the counter in this save (docs/systems.md, "Commands"): the villager of every visit and
the cast of every scene that has gone behind the player, by a recorded result or a commission on the ledger. Derived
from the state, never stored, so replay gives the same answer. A villager not yet met has their account-book page
opened beside them when they first come to the counter."""

from ..content import Content
from ..state import State


def met(state: State, content: Content) -> frozenset[str]:
    gone = {beat for beat, _ in state.results} | {o.visit for o in state.ledger}
    people = {v.villager for v in content.visits if v.id in gone}
    for scene in content.scenes:
        if scene.id in gone:
            people.update(scene.cast)
    return frozenset(people)
