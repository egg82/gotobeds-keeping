"""A pool customer who can owe a made remedy is listed only for seasons the draw can bring them in
(`content/supply_checks.py`, `never_drawable`): Tom comes to the counter only after Lady Day, so his stiff ache, owed a
mustard plaster, is drawable on no winter day; Ivy's grief, given from the shelf and waiting on a later beat, is not held
to it."""
from dataclasses import replace

from gotobeds_app.content.supply_checks import owed_drawable
from gotobeds_app.engine import World
from gotobeds_app.services import shipped

LIB = shipped()
POOL = LIB.content.customers.pool if LIB.content.customers is not None else ()


def _never(seasons: dict[str, tuple[str, ...]]) -> list[tuple[str, ...]]:
    customers = LIB.content.customers
    assert customers is not None
    pool = tuple(replace(c, seasons=seasons.get(c.visit, c.seasons)) for c in customers.pool)
    content = replace(LIB.content, customers=replace(customers, pool=pool))
    return [(POOL[int(p.where.split("[")[1].split("]")[0])].visit, *p.detail)
            for p in owed_drawable(content, LIB.calendar, World(LIB.calendar, content))]


def test_an_owed_visit_listed_for_a_season_it_never_comes_in_is_caught_and_a_shelf_one_is_not():
    assert _never({}) == []
    assert _never({"tom_ache_stiff": ("winter", "thaw"), "ivy_sleep_grief_green": ("thaw", "green")}) == [
        ("tom_ache_stiff", "winter")]
