"""Why a fork could not finish: for each thing the work needs that the search never held, where its sources were accepted
or refused, and for night work, each night's refusal. Ids, days and codes only."""

from gotobeds_app.engine import Open, Slot, State, World, call_work, forget_work, night_work, offers, recipe_for, release_work

from ..deadlines import calling_needs


def _short(world: World, entry: Open) -> list[tuple[str, int]]:
    """What the work uses up, with how many: the owed remedy's recipe's inputs, or a calling back's bottle stock."""
    recipe = recipe_for(world, entry.owes) if entry.owes is not None else None
    stock = list(recipe.inputs) if recipe is not None else []
    return stock + [(x, 1) for x in (calling_needs(world, entry.calls) if entry.calls is not None else ())]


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
    for item, n in _short(world, entry):
        if max((st.held(item) for st in seen), default=0) < n:
            parts.append(f"{item} never held ({_sources(world, seen, item)})")
    if entry.at_night:
        parts.append(f"nights {_nights(world, seen, entry.visit)}")
    return "; ".join(parts) or "everything held, no path made and gave it in time"
