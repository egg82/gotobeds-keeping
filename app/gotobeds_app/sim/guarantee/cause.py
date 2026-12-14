"""Why a fork could not finish: for each thing the work needs that the search never held, where its sources were accepted
or refused, or the cap it asks past (`cap.past_cap`), and for night work, each night's refusal. Ids, days and codes only."""

from gotobeds_app.engine import (
    Open, Slot, State, World, call_work, counted, forget_work, night_work, offers, recipe_for, release_work,
)
from gotobeds_app.engine.supply.cap import past_cap

from ..deadlines import work_needs


def uses(world: World, entry: Open) -> list[tuple[str, int]]:
    """What the work uses up, with how many: the owed remedy's recipe's inputs, or its night work's stock (`work_needs`)."""
    recipe = recipe_for(world, entry.owes) if entry.owes is not None else None
    stock = list(recipe.inputs) if recipe is not None else []
    return stock + list(counted(work_needs(world, entry)))


def _sources(world: World, seen: tuple[State, ...], item: str) -> str:
    where: list[str] = []
    for s in (s for s in world.content.sourcing if any(x == item for x, _ in s.brings)):
        met = sorted({(st.day, list(Slot).index(st.slot), o.refused or "accepted") for st in seen
                      for o in offers(st, world) if o.sourcing.id == s.id})
        where.append(f"{s.id} " + (",".join(f"{d}{list(Slot)[i].value[0]}:{code}" for d, i, code in met) or "never offered"))
    return "; ".join(where) or "no sourcing brings it"


def _nights(world: World, seen: tuple[State, ...], visit: str) -> str:
    nights = {st.day: w.refused or "open" for st in seen if st.slot is Slot.NIGHT
              for w in (*night_work(st, world), *release_work(st, world), *call_work(st, world), *forget_work(st, world))
              if w.visit == visit}
    return ",".join(f"{d}:{code}" for d, code in sorted(nights.items())) or "no night reached"


def cause(world: World, entry: Open, seen: tuple[State, ...]) -> str:
    recipe = recipe_for(world, entry.owes) if entry.owes is not None else None
    parts: list[str] = []
    if recipe is not None and recipe.known_day > entry.due:
        parts.append(f"{recipe.id} known from day {recipe.known_day}")
    short = [(item, n) for item, n in uses(world, entry) if max((st.held(item) for st in seen), default=0) < n]
    capped = {x: most for x, _, most in past_cap(world.content, short)}
    for item, n in short:
        parts.append(f"{item} {n} past the cap of {capped[item]}" if item in capped
                     else f"{item} never held ({_sources(world, seen, item)})")
    if entry.at_night:
        parts.append(f"nights {_nights(world, seen, entry.visit)}")
    return "; ".join(parts) or "everything held, no path made and gave it in time"
