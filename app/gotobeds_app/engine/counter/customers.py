"""Who of the front room's ordinary customers comes (docs/decisions.md, "The front room's ordinary customers"). How
many come in a slot is the played day's `customers`, written data; who comes, and with what, is Chance's, so every one
of them pays the same and moves no trust.

The draws run through each season's played days in order, slot by slot, and each is a shuffle bag (`chance.py`, `nth`):
stream `customers.<season>` picks the villager from those the season's pool holds, passing over (and spending) one who
is already in the slot or whom the day's own beats bring; then `customers.<season>.<villager>` picks that villager's
problem from their visits in the season's pool. So nobody comes twice in a slot, and no villager-and-problem pair comes
again before that villager's bag for the season has come round. The count of every stream at any slot is fixed by the
calendar and the content, so nothing is kept on the state: the same seed brings the same customers to the same slot, and
replay never sees a draw."""

from ..chance import nth
from ..content import Content, Customers
from ..day import Slot
from ..passing.kept import Kept
from ..world import World

FRONT = (Slot.MORNING, Slot.AFTERNOON)

_kept = Kept[tuple[int, str], dict[tuple[int, Slot], tuple[str, ...]]]()


def theirs(content: Content, day: int) -> frozenset[str]:
    """The villagers the beats placed on `day` bring: each visit's villager and each scene's cast, in any slot."""
    played = content.played_by_day.get(day)
    beats = () if played is None else (b for bs in played.beats.values() for b in bs)
    out: set[str] = set()
    for b in beats:
        visit, scene = content.visit_by_id.get(b), content.scene_by_id.get(b)
        out |= {visit.villager} if visit is not None else set(scene.cast) if scene is not None else set()
    return frozenset(out)


def _villagers(content: Content, pool: Customers, season: str) -> tuple[str, ...]:
    return tuple(dict.fromkeys(content.visit_by_id[c.visit].villager for c in pool.of(season)))


def _season(world: World, pool: Customers, seed: int, season: str) -> dict[tuple[int, Slot], tuple[str, ...]]:
    content = world.content
    villagers = _villagers(content, pool, season)
    problems = {v: tuple(c.visit for c in pool.of(season) if content.visit_by_id[c.visit].villager == v) for v in villagers}
    drawn = {v: 0 for v in villagers}
    n, out = 0, dict[tuple[int, Slot], tuple[str, ...]]()
    for played in content.days.played:
        if world.calendar.facts(played.day).season != season:
            continue
        away = theirs(content, played.day)
        for slot in FRONT:
            came: list[str] = []
            for _ in range(2 * len(villagers)):
                if len(came) >= played.customers.get(slot, 0):
                    break
                who = nth(seed, f"customers.{season}", n, villagers)
                n += 1
                if who in away or any(content.visit_by_id[c].villager == who for c in came):
                    continue
                came.append(nth(seed, f"customers.{season}.{who}", drawn[who], problems[who]))
                drawn[who] += 1
            if came:
                out[played.day, slot] = tuple(came)
    return out


def coming(world: World, seed: int, day: int, slot: Slot) -> tuple[str, ...]:
    """The visit ids of the ordinary customers who come in `slot` on `day`, in the order they come; none on a day that
    is not played, at night, or with no pool. Each season's draws are worked out once per seed and content."""
    pool = world.content.customers
    season = world.calendar.facts(day).season
    if pool is None or season is None or slot not in FRONT:
        return ()
    kept = _kept.of(world.content, world)
    if (seed, season) not in kept:
        kept[seed, season] = _season(world, pool, seed, season)
    return kept[seed, season].get((day, slot), ())


def is_customer(world: World, beat: str) -> bool:
    """`beat` is one of the pool's visits."""
    pool = world.content.customers
    return pool is not None and beat in pool.visits
