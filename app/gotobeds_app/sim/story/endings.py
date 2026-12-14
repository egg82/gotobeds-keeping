"""The ending comes true (docs/decisions/endings.md, "The patron who trusts you most picks the ending"): once an ending
is reached it stays the one reached, with its colouring and door, whatever is done after; and when it is first reached,
what it says of the save holds. The shop only when no working was ever done; Spread thin only when no way is finished;
Everyone else is all right only when no keeping, calling back or forgetting was done; a patron's or a pair's ending
only for a patron whose way is finished, and never with one of its own patrons at the door; a mix only with both
patrons' trust above 0, the ways its row requires finished, or unfinished, and the results its row's `when` names
standing so; the marsh only from the walk's
dawn; Nine nights with Ebba at the back step only once Bryony has said she won't cross the yard (`ebba_post_0`), which its
dusk on the step repeats (`nine_dusk_step`). Once an ending is fixed a command changes nothing but the time (day, slot,
hours, beat and turn), the scenes it records seen, and what that ending's own scenes write: the grimoire entries learned on them, by their being shown or by
meeting their cast, and their steps exactly as `scene_step` writes them (docs/decisions/endings.md, "Once an ending is
fixed, play is its own scenes")."""

from dataclasses import fields, replace

from gotobeds_app.engine import (BACK_STEP, Met, Reached, Shown, State, When, World, about_ending, counter, ending,
                                 finishing_piece, holds, post_on, scene_step, trust, walk_day)

from ..showings import cast_of
from ..violation import ENDING_FROZEN, ENDING_RULE, Violation

TIME = frozenset({"day", "slot", "hours_left", "beat", "turn", "results", "learned"})
"""The fields a command may change once an ending is fixed; `results` only by scenes recorded seen, `learned` only by
entries a scene of the fixed ending writes; `passed` too, but only by the beats `results` recorded; `met` too,
but only by the cast of the beats the command showed (the one at the counter and those it recorded)."""

HARMFUL = ("keeping", "calling_back", "forgetting")
YARD_REPORT = "ebba_post_0"
"""Bryony's report, the one time she avoids the back door, that she won't cross the yard while Ebba stands at the step."""


def _finished(state: State, world: World, patron: str) -> bool:
    end = finishing_piece(world, patron)
    return end is not None and any(x == end.id for x, _ in state.learned)


def broken_rule(state: State, world: World, reached: Reached) -> str | None:
    kinds = {kind for _, kind in state.workings}
    walked = walk_day(state, world)
    if (reached.kind == "marsh") != (walked is not None and state.day >= walked):
        return f"{reached.id} reached with the walk's dawn at {walked}, on day {state.day}"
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
    if reached.id == "nine_nights" and post_on(state, state.day) == BACK_STEP and all(b != YARD_REPORT for b, _ in state.results):
        return f"{reached.id} reached with Ebba at the back step and Bryony's report that she won't cross the yard unheard"
    return _broken_mix(state, world, reached) if reached.kind == "mix" else None


def _broken_mix(state: State, world: World, reached: Reached) -> str | None:
    row = next((e for e in world.content.endings.endings if e.id == reached.id), None) if world.content.endings else None
    if row is None:
        return None
    if any(trust(state, p) <= 0 for p in row.patrons):
        return f"{reached.id} reached with a patron's trust at 0 or below"
    if any(not _finished(state, world, p) for p in row.finished) or any(_finished(state, world, p) for p in row.unfinished):
        return f"{reached.id} reached without the ways its row requires"
    if not holds(state, world, row.when):
        return f"{reached.id} reached without the results its row's when names"
    return None


def fixed_day(state: State, world: World) -> int | None:
    """The day the save's ending was fixed: the walk's dawn for the marsh, the ending day for any other; None before."""
    endings = world.content.endings
    if state.ending is None or endings is None:
        return None
    return walk_day(state, world) if state.ending.kind == "marsh" else endings.day


def changed_after(state: State, after: State, world: World) -> list[str]:
    """The fields `after` changed from `state` that a command may not change once an ending is fixed: any but the time,
    or beyond what the fixed ending's own scenes it recorded seen write."""
    scenes = {s.id: s for s in world.content.scenes}
    new = after.results[len(state.results):]
    stepped = state
    for b, _ in new:
        stepped = scene_step(stepped, world, scenes[b]) if b in scenes and _ending_scene(world, state, b) else stepped
    if set(state.passed) ^ set(after.passed) <= {b for b, _ in new}:
        stepped = replace(stepped, passed=after.passed)
    here = counter(state, world)
    showed = {w for b in (*(b for b, _ in new), *(() if here is None else (here,))) for w in cast_of(world, b)}
    if after.met[:len(state.met)] == state.met and set(after.met[len(state.met):]) <= showed:
        stepped = replace(stepped, met=after.met)
    moved = [f.name for f in fields(State) if f.name not in TIME and getattr(stepped, f.name) != getattr(after, f.name)]
    if after.results[:len(state.results)] != state.results or any(b not in scenes or r != "seen" for b, r in new):
        moved.append("results")
    if after.learned[:len(state.learned)] != state.learned or \
            not all(_by_ending(world, state, x, showed) for x, _ in after.learned[len(state.learned):]):
        moved.append("learned")
    return moved


def _by_ending(world: World, state: State, entry: str, showed: set[str]) -> bool:
    """`entry` is written by a scene of the save's fixed ending: learned on it or by its being shown, or by meeting one
    of `showed`, who this command brought to the counter (the ending day's own beats come whole, the Assessor's weighing
    among them)."""
    learned = next(e for e in world.content.grimoire.entries if e.id == entry).learned
    if isinstance(learned, Met):
        return learned.villager in showed
    beat = learned.beat if isinstance(learned, (When, Shown)) else None
    return beat is not None and _ending_scene(world, state, beat)


def _ending_scene(world: World, state: State, beat: str) -> bool:
    """`beat` is one of the save's fixed ending's own scenes (`about_ending`), the only ones that write the save."""
    return state.ending is not None and about_ending(world, beat, state.ending.id)


def check_ending(state: State, after: State, world: World) -> list[Violation]:
    if state.ending is not None and (moved := changed_after(state, after, world)):
        return [Violation(ENDING_FROZEN, f"{state.ending.id} fixed, and a command changed {moved}")]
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
