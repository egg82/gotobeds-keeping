"""Who of the front room's ordinary customers comes (docs/decisions.md, "The front room's ordinary customers"). How
many come in a slot is written data: the played day's `customers`. Who comes, and with what, is Chance's, so every one of
them pays the same and moves no trust.

The draws run through each season's played days in order, slot by slot, and each is a shuffle bag (`chance.py`, `nth`):
stream `customers.<season>` picks the villager from those the season's pool holds, passing over (and spending) one who
is already in the slot, whom the day's own beats bring, or whose bag for the season is spent; then `customers.<season>.<villager>` picks that villager's
problem from their visits in the season's pool. On a day whose `customers_ask` is `"wrong"`, a villager with no visit
asking for the wrong remedy is passed over the same way, and the problem draw passes over (and spends) any they ask
right (`asks_wrong`). So nobody comes twice in a slot, and no villager-and-problem pair comes
again in a season: a villager whose bag is spent stays out of the draw until the season turns, and a slot with nobody
left to draw has fewer than its written count. The count of every stream at any slot is fixed by the
calendar and the content, so no draw is kept on the state: the same seed brings the same customers to the same slot, and
replay never sees a draw."""

from ..chance import nth
from ..content import Content, Customers, Visit
from ..day import Slot
from ..passing.kept import Kept
from ..world import World

FRONT = (Slot.MORNING, Slot.AFTERNOON)

SERVE_HOURS = 1
"""Hours serving an ordinary customer takes, flat: the remedy is made up on the spot (design ruling on #428). Story visits
cost nothing to serve."""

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


def asks_wrong(visit: Visit) -> bool:
    """The remedy `visit` asks for is not the one it needs: a reply of it meets only the request."""
    return any(r.meets == "request" for r in visit.on_outcome.values())


def _problem(content: Content, seed: int, stream: str, drawn: dict[str, int], who: str, problems: tuple[str, ...],
             wrong: bool) -> str | None:
    """`who`'s next problem from their bag, or None once it is spent. On a day whose customers ask wrong it passes over
    (and spends) any they ask right."""
    while drawn[who] < len(problems):
        visit = nth(seed, stream, drawn[who], problems)
        drawn[who] += 1
        if not wrong or asks_wrong(content.visit_by_id[visit]):
            return visit
    return None


def _season(world: World, pool: Customers, seed: int, season: str) -> dict[tuple[int, Slot], tuple[str, ...]]:
    content = world.content
    villagers = _villagers(content, pool, season)
    problems = {v: tuple(c.visit for c in pool.of(season) if content.visit_by_id[c.visit].villager == v) for v in villagers}
    drawn = {v: 0 for v in villagers}
    n, out = 0, dict[tuple[int, Slot], tuple[str, ...]]()
    for played in content.days.played:
        if world.calendar.facts(played.day).season != season:
            continue
        wrong = played.customers_ask == "wrong"
        away = theirs(content, played.day) | (
            {v for v in villagers if not any(asks_wrong(content.visit_by_id[x]) for x in problems[v])} if wrong else frozenset[str]())
        for slot in FRONT:
            came: list[str] = []
            for _ in range(2 * len(villagers)):
                if len(came) >= played.customers.get(slot, 0):
                    break
                who = nth(seed, f"customers.{season}", n, villagers)
                n += 1
                if who in away or drawn[who] >= len(problems[who]) or any(content.visit_by_id[c].villager == who for c in came):
                    continue
                visit = _problem(content, seed, f"customers.{season}.{who}", drawn, who, problems[who], wrong)
                if visit is not None:
                    came.append(visit)
            if came:
                out[played.day, slot] = tuple(came)
    return out


def coming(world: World, seed: int, day: int, slot: Slot) -> tuple[str, ...]:
    """The visit ids of the ordinary customers who come in `slot` on `day`, in the order they come; none on a day that is
    not played, at night, or with no pool. Each season's draws are worked out once per seed and content."""
    pool = world.content.customers
    season = world.calendar.facts(day).season
    if pool is None or season is None or slot not in FRONT:
        return ()
    kept = _kept.of(world.content, world)
    if (seed, season) not in kept:
        kept[seed, season] = _season(world, pool, seed, season)
    return kept[seed, season].get((day, slot), ())


def serve_hours(world: World, visit: str) -> int:
    """The hours a `Serve` of `visit` spends: `SERVE_HOURS` for an ordinary customer, else 0."""
    return SERVE_HOURS if is_customer(world, visit) else 0


def is_customer(world: World, beat: str) -> bool:
    """`beat` is one of the pool's visits."""
    pool = world.content.customers
    return pool is not None and beat in pool.visits
