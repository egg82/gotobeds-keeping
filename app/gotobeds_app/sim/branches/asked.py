"""Asking branches: for a `when` on whether a villager has asked for a keeping, a steered run plays each of that
villager's visits placed on or before the gated beat's day (only those offering the `keeping` named, when one is) so
the asking lands in the state aimed at. `"asked"` takes a reply whose `asker` is the villager; `"never"` takes a reply
that keeps the work with someone else asking (the shopkeeper cutting in), or lets the visit go when none does."""

from gotobeds_app.engine import Visit, World

from .steer import Aim
from .placed import LET_GO, placed_before


def _aim(visit: Visit, villager: str, state: str, keeping: str | None) -> Aim | None:
    asked = [o for o, r in visit.on_outcome.items() if r.asker == villager and keeping in (None, r.works)]
    if not asked:
        return None
    if state == "asked":
        return (visit.id, asked[0])
    other = next((o for o, r in visit.on_outcome.items() if r.works is not None and r.asker != villager), None)
    return (visit.id, other or LET_GO[visit.kind])


def asked_aims(world: World, villager: str, state: str, day: int, keeping: str | None = None) -> tuple[Aim, ...]:
    """Aims for `villager`'s visits placed on or before `day` that can record them as asking (for the ring `keeping`
    alone, when given)."""
    return tuple(a for v in placed_before(world, villager, day) if (a := _aim(v, villager, state, keeping)) is not None)


# Reason: otherwise the diligent player can spend the slot's hours on owed work and let the ask go, so a reachable form reads as unreached.
def performed(world: World, beat: str) -> tuple[Aim, ...]:
    """A gated ask whose pick performs a daylight form, aimed at that pick, as `left_alone` aims a second chance: the run
    steered to bring it also takes the form when it comes, ahead of owed work that would spend the slot's hours."""
    visit = world.content.visit_by_id.get(beat)
    pick = None if visit is None else next((p.outcome for p in visit.picks if (r := visit.on_outcome.get(p.outcome))
                                           is not None and r.daylight is not None), None)
    return () if pick is None else ((beat, pick),)
