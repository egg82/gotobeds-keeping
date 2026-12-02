"""A forgetting's outcome paid for beyond the recipes a run can be sure of: when its cheapest burn costs more memories
than the recipes offered by the gated beat's day (`recipes_offered`) whose every input grows in the herb bed, the run takes
a rarity from a patron to make one recipe more. Nothing else is sure: a slot is held only for work owed, so an afternoon
the cart comes may pass before the forgetting is owed. A recipe counts when it is known by then and each input the herb
bed lacks is brought by a rarity term on a visit placed before the forgetting's own visit whose every rarity brings it; the run plays the last such visit into owing its
work and takes a rarity (`terms.py`), and the steered player makes the recipe before the burn (`steer.py`)."""

from gotobeds_app.content import Library
from gotobeds_app.content.forgettings import recipes_offered
from gotobeds_app.engine import Recipe, When, World, stopped
from gotobeds_app.minigames import forget

from .placed import placed_days
from .steer import Aim
from .terms import PREFIX


def cheapest(library: Library, world: World, c: When, state: str) -> int | None:
    """The fewest herbs a winning burn of the forgetting `c`'s beat owes takes to end in `state`; None when `c` is not
    on such an outcome."""
    visit = next((v for v in world.content.visits if v.id == c.beat), None)
    cases = [] if visit is None else [library.forgettings[r.forgets] for r in visit.on_outcome.values()
                                      if r.forgets and r.forgets in library.forgettings]
    costs = [len(forget.reading(case, p).burnt) for case in cases for p in forget.winners(case)
             if case.outcomes[forget.reading(case, p).verdict or ""] == state]
    return min(costs) if costs else None


def _bringing(world: World, item: str, day: int) -> str | None:
    """The last visit placed before `day` whose reply offers rarities that all bring `item`. A second chance is never
    it: it comes only while its first offer stands unmet, and the run takes the first."""
    days = placed_days(world)
    for v in sorted((v for v in world.content.visits if days.get(v.id, day) < day and v.second_chance_of is None),
                    key=lambda v: -days[v.id]):
        for reply in v.on_outcome.values():
            rarities = [t for t in reply.terms if t.kind == "rarity"]
            if rarities and all(item in dict(t.brings) for t in rarities):
                return v.id
    return None


def _to_hand(world: World, item: str) -> bool:
    """`item` grows in the herb bed, so it is offered every day (`supply/schedule.py`, `offered`)."""
    return any(i.id == item and any(s.kind == "herb_bed" for s in i.supplies) for i in world.content.ingredients)


def _rarities(world: World, recipe: Recipe, asked: int) -> list[str] | None:
    """The visits placed before `asked` whose rarities bring what the herb bed lacks for `recipe`; None when one is
    missing."""
    lacking = [x for x, _ in recipe.inputs if not _to_hand(world, x)]
    found = [_bringing(world, x, asked) for x in lacking]
    return None if None in found else [v for v in found if v is not None]


def memory_aims(library: Library, world: World, c: When, state: str, day: int) -> tuple[Aim, ...] | None:
    """The rarity aims that let a steered run pay for `c`'s outcome `state` by `day`: empty when the offered recipes
    already pay, None when no rarity makes up the difference."""
    recipes = {r.id: r for r in world.content.recipes}
    offer = [r for r in recipes_offered(world, day) if all(_to_hand(world, x) for x, _ in recipes[r].inputs)]
    cost = cheapest(library, world, c, state)
    if cost is None or cost <= len(offer):
        return ()
    asked = placed_days(world).get(c.beat or "", day)
    more = [found for r in world.content.recipes if r.id not in offer and r.known_day <= day and not stopped(world, r)
            and (found := _rarities(world, r, asked)) is not None]
    if len(offer) + len(more) < cost:
        return None
    return tuple(dict.fromkeys((v, PREFIX + "rarity") for found in more[:cost - len(offer)] for v in found))
