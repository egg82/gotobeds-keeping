"""The ending comes true (docs/decisions.md, "The patron who trusts you most picks the ending"): once an ending is reached
it stays the one reached, with its colouring and door, whatever is done after; and when it is first reached, what it
says of the save holds. The shop only when no working was ever done; Spread thin only when no way is finished;
Everyone else is all right only when no keeping, calling back or forgetting was done; a patron's or a pair's ending
only for a patron whose way is finished, and never with one of its own patrons at the door; a mix only with both
patrons' trust above 0 and the ways its row requires finished, or unfinished, standing so."""

from gotobeds_app.engine import Reached, State, World, ending, finishing_piece, trust

from ..violation import ENDING_RULE, Violation

HARMFUL = ("keeping", "calling_back", "forgetting")


def _finished(state: State, world: World, patron: str) -> bool:
    end = finishing_piece(world, patron)
    return end is not None and any(x == end.id for x, _ in state.learned)


def broken_rule(state: State, world: World, reached: Reached) -> str | None:
    kinds = {kind for _, kind in state.workings}
    if (reached.kind == "shop") != (not kinds):
        return f"{reached.id} reached with {len(state.workings)} workings done"
    if reached.kind == "everyone_else" and kinds & set(HARMFUL):
        return f"{reached.id} reached after a harmful working"
    patrons = [v.id for v in world.content.villagers if v.role == "patron"]
    if reached.kind == "spread_thin" and any(_finished(state, world, p) for p in patrons):
        return f"{reached.id} reached with a way finished"
    chosen = next((e.patrons for e in world.content.endings.endings if e.id == reached.id), ()) if world.content.endings else ()
    if reached.kind in ("patron", "mix") and not any(_finished(state, world, p) for p in chosen):
        return f"{reached.id} reached with none of its patrons' ways finished"
    if reached.door is not None and reached.door in chosen:
        return f"{reached.id} has its own patron {reached.door} at the door"
    return _broken_mix(state, world, reached) if reached.kind == "mix" else None


def _broken_mix(state: State, world: World, reached: Reached) -> str | None:
    row = next((e for e in world.content.endings.endings if e.id == reached.id), None) if world.content.endings else None
    if row is None:
        return None
    if any(trust(state, p) <= 0 for p in row.patrons):
        return f"{reached.id} reached with a patron's trust at 0 or below"
    if any(not _finished(state, world, p) for p in row.finished) or any(_finished(state, world, p) for p in row.unfinished):
        return f"{reached.id} reached without the ways its row requires"
    return None


def check_ending(state: State, after: State, world: World) -> list[Violation]:
    now = ending(after, world)
    if now is None:
        return []
    was = ending(state, world)
    if was is not None:
        moved = (was.id, was.colouring, was.door) != (now.id, now.colouring, now.door)
        return [Violation(ENDING_RULE, f"the ending moved from {was.id}:{was.colouring} to {now.id}:{now.colouring} "
                                       "after it was reached")] if moved else []
    broken = broken_rule(after, world, now)
    return [] if broken is None else [Violation(ENDING_RULE, broken)]
