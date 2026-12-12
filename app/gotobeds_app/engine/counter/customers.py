"""Who of the front room's ordinary customers comes (docs/decisions/counter.md, "The front room's ordinary customers").
How many come in a slot is written data, the played day's `customers`, less one for each daylight form the slot places
(`wanted`: a form displaces a customer, docs/decisions/workings.md, "Every working has an everyday form at the
counter"). Who comes, and with what, is Chance's, so every
one of them pays the same and moves no trust.

The draws run through the played days in order, slot by slot, each season name keeping its own bag. A season deals its
villagers in rounds: round `k` is block `k` of stream `customers.<season>` (`chance.py`, `nth`), so a slot takes, of the
villagers with visits left who can come, the one who has had the fewest turns, the earliest in that round's shuffle. A
villager who cannot come (already in the slot, brought by the day's own beats, or, on a day whose `customers_ask` is
`"wrong"`, with no visit asking for the wrong remedy) keeps their turns and comes first once they can; they never hold the
slot. So no villager comes twice while another with visits left who could have come that slot has not come once. Then
`customers.<season>.<villager>` orders that villager's problems from their visits in the season's pool, and the draw takes
the first left, on a wrong day passing over (and spending) any they ask right (`asks_wrong`). Nobody comes twice in a
slot, and no villager-and-problem pair comes again in a season. A case family (`family`: a villager's visits that open
on one request line) that came fewer than the pool's `recur_gap` days ago is passed over like an entry that cannot come
(never spent). Whether a visit of a family says its `again` line is the save's, not the draw's: `has_come`.

A visit that came in any earlier slot of the game is seen. While the season's bag holds a visit not yet seen, a seen one
counts as no visit left: it is skipped, never spent, and no villager holding only seen visits is drawn. Once every visit
left in the bag is seen, the seen ones come back. A slot with nobody who can come has fewer than its written count. The
count of every stream at any slot is fixed by the calendar and the content, and so is what was seen, so no draw is kept
on the state: the same seed brings the same customers to the same slot, and replay never sees a draw. Before any season
has turned nothing is seen but what the season itself drew, so the first season's draws are those of the rule without
seen. An entry that waits (`events`, or a `when` on beats) is passed over on a day it cannot come (`off_on`), never spent, and the
season's shuffles hold it all the same, so it changes no draw before the day it opens (the draws are kept per seed and per `holding`)."""

from collections.abc import Callable, Collection
from dataclasses import dataclass, field

from ..chance import block
from ..content import Content, Customer, Customers, PlayedDay, Visit
from ..day import Slot
from ..passing.beat_state import holds
from ..passing.kept import Kept
from ..state import State
from ..world import World

FRONT = (Slot.MORNING, Slot.AFTERNOON)

SERVE_HOURS = 1
"""Hours serving an ordinary customer takes, flat: the remedy is made up on the spot (design ruling on #428). Story visits
cost nothing to serve."""

_kept = Kept[tuple[int, frozenset[int] | None], dict[tuple[int, Slot], tuple[str, ...]]]()
_placed = Kept[None, dict[str, int]]()


def family(content: Content, visit: str) -> tuple[str, str]:
    """The case family `visit` belongs to: its villager and the line its request opens on, which every size of one case
    shares."""
    v = content.visit_by_id[visit]
    return v.villager, v.request[0]


def family_key(content: Content, visit: str) -> str:
    """Where `State.said` keeps that `visit`'s case family came to the counter: the family's request line, so no villager's
    own once-limited lines are mistaken for it."""
    return f"family:{content.visit_by_id[visit].request[0]}"


def places_form(content: Content, beat: str) -> bool:
    """`beat` is an ask visit with a pick whose reply performs a daylight form."""
    visit = content.visit_by_id.get(beat)
    return visit is not None and any(r.daylight is not None for r in visit.on_outcome.values())


def placed_day(content: Content, beat: str) -> int | None:
    """The played day `beat` is placed on, in any slot; None if no played day places it."""
    kept = _placed.of(content)
    if None not in kept:
        days = dict[str, int]()
        for d in content.days.played:
            for bs in d.beats.values():
                for b in bs:
                    days.setdefault(b, d.day)
        kept[None] = days
    return kept[None].get(beat)


def after_day(content: Content, entry: Customer) -> int:
    """The last day an entry's `when` still waits on: the latest day a beat it names is placed (0 with no `when`). The
    entry comes only on later days, so a beat's result is settled before it counts."""
    days = (placed_day(content, c.beat) for c in entry.when.conditions if c.beat is not None) if entry.when else ()
    return max((d or 0 for d in days), default=0)


_holding = Kept[None, frozenset[int]]()


def holding(state: State, world: World) -> frozenset[int]:
    """The pool entries whose `when` holds in `state` (positions in `Customers.pool`); entries with no `when` are not
    listed. Kept per state: every slot of every day read from one state asks it."""
    kept = _holding.of(state, world)
    if None not in kept:
        kept[None] = _holding_now(state, world)
    return kept[None]


def _holding_now(state: State, world: World) -> frozenset[int]:
    pool = world.content.customers
    return frozenset() if pool is None else frozenset(
        i for i, c in enumerate(pool.pool) if c.when is not None and holds(state, world, c.when))


@dataclass
class _Guaranteed:
    """The route-plant remedies of a pool and, for each, the days its finish is guaranteed (worked out once, on asking), for the
    parts of the content that decide it."""
    parts: tuple[object, ...]
    routed: frozenset[str]
    days: dict[tuple[str, int], bool] = field(default_factory=dict[tuple[str, int], bool])


_guaranteed = Kept[None, _Guaranteed]()


def unfinished_on(world: World, day: int) -> frozenset[str]:
    """The pool's visits that owe a made remedy of a route's plant (`routed`) whose finish is not guaranteed by the pool's
    `promise_days` after `day` (`finishable`): the draw does not bring them that day. Kept for every world that shares the
    recipes, ingredients, sourcing, lots, picking and calendar, since a draw asks every played day."""
    pool, content = world.content.customers, world.content
    if pool is None or pool.promise_days is None:
        return frozenset()
    from ..supply.guarantee import finishable, routed  # the guarantee reads making, which reads the counter, which reads this module
    parts = (content.recipes, content.ingredients, content.lots, content.picking, pool.promise_days)
    kept = _guaranteed.of(content.sourcing, world.calendar)
    got = kept.get(None)
    if got is None or any(a is not b for a, b in zip(got.parts, parts)):
        owed = {r.hands_over for c in pool.pool if (v := content.visit_by_id.get(c.visit)) is not None
                for r in v.on_outcome.values() if r.hands_over is not None}
        got = kept[None] = _Guaranteed(parts, frozenset(r for r in owed if routed(world, r)))

    def assured(remedy: str) -> bool:
        if (remedy, day) not in got.days:
            got.days[remedy, day] = finishable(world, remedy, day, day + (pool.promise_days or 0))
        return got.days[remedy, day]

    return frozenset(c.visit for c in pool.pool if (v := content.visit_by_id.get(c.visit)) is not None
                     and not all(assured(r.hands_over) for r in v.on_outcome.values() if r.hands_over in got.routed))


def waiting_on(world: World, day: int, held: frozenset[int] | None) -> frozenset[str]:
    """The pool's visits that wait on `day`: an entry whose `events` skip the day, or whose `when` has not held yet
    (`held` None: every `when` holds)."""
    pool = world.content.customers
    if pool is None:
        return frozenset()
    events = {m.id for m in world.calendar.facts(day).events}
    return frozenset(
        c.visit for i, c in enumerate(pool.pool)
        if (c.events is not None and not events & set(c.events))
        or (c.when is not None and (day <= after_day(world.content, c) or (held is not None and i not in held))))


def off_on(world: World, day: int, held: frozenset[int] | None) -> frozenset[str]:
    """The pool's visits that cannot come on `day`: those that wait (`waiting_on`) and those owing a made remedy whose
    finish is not guaranteed (`unfinished_on`)."""
    return waiting_on(world, day, held) | unfinished_on(world, day)


def theirs(content: Content, day: int) -> frozenset[str]:
    """The villagers the beats placed on `day` bring: each visit's villager and each scene's cast, in any slot."""
    played = content.played_by_day.get(day)
    beats = () if played is None else (b for bs in played.beats.values() for b in bs)
    out: set[str] = set()
    for b in beats:
        visit, scene = content.visit_by_id.get(b), content.scene_by_id.get(b)
        out |= {visit.villager} if visit is not None else set(scene.cast) if scene is not None else set()
    return frozenset(out)


def asks_wrong(visit: Visit) -> bool:
    """The remedy `visit` asks for is not the one it needs: a reply of it meets only the request."""
    return any(r.meets == "request" for r in visit.on_outcome.values())


def away_on(content: Content, day: int, villagers: tuple[str, ...], problems: dict[str, tuple[str, ...]],
            wrong: bool) -> frozenset[str]:
    """The villagers the draw passes over on `day`: those its own beats bring and, when customers ask wrong, those with no
    visit asking the wrong remedy."""
    none_wrong = {v for v in villagers if not any(asks_wrong(content.visit_by_id[x]) for x in problems[v])} if wrong else set[str]()
    return theirs(content, day) | none_wrong


@dataclass
class _Round:
    """A season's turns: how many each villager has had, and so who is next."""
    seed: int
    season: str
    villagers: tuple[str, ...]
    turns: dict[str, int] = field(default_factory=dict[str, int])
    shuffles: dict[int, list[str]] = field(default_factory=dict[int, list[str]])

    def take(self, can: Callable[[str], bool]) -> str | None:
        """The villager who `can` come and has had the fewest turns, the earliest in that round's shuffle among them
        (round `k` is block `k` of the stream, `chance.py`, `nth`); None when no one can. A villager who could not come
        keeps their turns, so comes first once they can, and never holds the slot."""

        def key(v: str) -> tuple[int, int]:
            k = self.turns.get(v, 0)
            if k not in self.shuffles:
                self.shuffles[k] = block(self.seed, f"customers.{self.season}", k, self.villagers)
            return k, self.shuffles[k].index(v)

        who = min(filter(can, self.villagers), key=key, default=None)
        if who is not None:
            self.turns[who] = self.turns.get(who, 0) + 1
        return who


@dataclass
class _Bag:
    """A season's draw: its round, each villager's problems in their stream's order, and the problems spent."""
    content: Content
    round: _Round
    problems: dict[str, tuple[str, ...]]
    spent: set[str] = field(default_factory=set[str])

    def skips(self, seen: Collection[str], off: Collection[str]) -> Collection[str]:
        """What the draw passes over now: `off` (it cannot come today), and `seen` while a visit left in the bag that can
        come today is not in it."""
        fresh = any(x not in self.spent and x not in seen and x not in off for xs in self.problems.values() for x in xs)
        return {*off, *seen} if fresh else off

    def left(self, who: str, skip: Collection[str]) -> bool:
        return any(x not in self.spent and x not in skip for x in self.problems[who])

    def pick(self, who: str, skip: Collection[str], wrong: bool) -> str | None:
        """`who`'s next problem left and not in `skip`, or None once there is none. On a day whose customers ask wrong it
        passes over (and spends) any they ask right."""
        for visit in self.problems[who]:
            if visit in self.spent or visit in skip:
                continue
            self.spent.add(visit)
            if not wrong or asks_wrong(self.content.visit_by_id[visit]):
                return visit
        return None


def _bag(content: Content, pool: Customers, seed: int, season: str) -> _Bag:
    villagers = tuple(dict.fromkeys(content.visit_by_id[c.visit].villager for c in pool.of(season)))
    problems = dict[str, tuple[str, ...]]()
    for v in villagers:
        own = tuple(c.visit for c in pool.of(season) if content.visit_by_id[c.visit].villager == v)
        problems[v] = tuple(block(seed, f"customers.{season}.{v}", 0, own))
    return _Bag(content, _Round(seed, season, villagers), problems)


def wanted(content: Content, played: PlayedDay, slot: Slot) -> int:
    """How many ordinary customers `played` brings in `slot`, the one home of that number: what the day writes, capped on
    a story day, from the pool's `story_days` day on (a day that places, in a front-room slot, a visit that waits on
    nothing), then less one for each daylight form the slot places, never below none (a form takes a customer's place and
    still spends its hour). A visit with a `when` may not come, and whether it does cannot be read here, since the draw is
    worked out ahead of the save's state."""
    written = played.customers.get(slot, 0)
    story = None if content.customers is None else content.customers.story_days
    capped = written
    if story is not None and played.day >= story.from_day and slot in story.customers:
        visits = (content.visit_by_id[b] for s in FRONT for b in played.beats[s] if b in content.visit_by_id)
        capped = min(written, story.customers[slot]) if any(v.when is None for v in visits) else written
    forms = sum(1 for b in played.beats.get(slot, ()) if places_form(content, b))
    return max(0, capped - forms)


def _draws(world: World, pool: Customers, seed: int, held: frozenset[int] | None) -> dict[tuple[int, Slot], tuple[str, ...]]:
    content = world.content
    bags = dict[str, _Bag]()
    seen = set[str]()
    out = dict[tuple[int, Slot], tuple[str, ...]]()
    last = dict[tuple[str, str], int]()
    families = dict[tuple[str, str], list[str]]()
    for c in pool.pool:
        families.setdefault(family(content, c.visit), []).append(c.visit)
    for played in content.days.played:
        season = world.calendar.facts(played.day).season
        if season is None:
            continue
        bag = bags[season] if season in bags else bags.setdefault(season, _bag(content, pool, seed, season))
        wrong = played.customers_ask == "wrong"
        away = away_on(content, played.day, bag.round.villagers, bag.problems, wrong)
        off = off_on(world, played.day, held)
        for slot in FRONT:
            came: list[str] = []
            count = wanted(content, played, slot)
            waiting = _waiting(pool, families, last, played.day)
            while len(came) < count:
                skip = bag.skips(seen, off | waiting)
                here = {content.visit_by_id[c].villager for c in came}
                who = bag.round.take(lambda v: v not in away and v not in here and bag.left(v, skip))
                if who is None:
                    break
                visit = bag.pick(who, skip, wrong)
                if visit is not None:
                    came.append(visit)
                    seen.add(visit)
            for visit in came:
                last[family(content, visit)] = played.day
            if came:
                out[played.day, slot] = tuple(came)
    return out


def _waiting(pool: Customers, families: dict[tuple[str, str], list[str]], last: dict[tuple[str, str], int], day: int) -> frozenset[str]:
    """The pool's visits whose family came fewer than `recur_gap` days before `day`: the draw passes over them."""
    gap = pool.recur_gap
    return frozenset() if gap is None else frozenset(
        v for f, at in last.items() if day - at < gap for v in families.get(f, ()))


def coming(world: World, seed: int, day: int, slot: Slot, held: frozenset[int] | None = None) -> tuple[str, ...]:
    """The visit ids of the ordinary customers who come in `slot` on `day`, in the order they come; none on a day that is
    not played, at night, or with no pool. `held` is `holding` of the save asking (None: every `when` holds). The game's
    draws are worked out once per seed, content and `held`."""
    pool = world.content.customers
    if pool is None or world.calendar.facts(day).season is None or slot not in FRONT:
        return ()
    kept = _kept.of(world.content, world)
    if (seed, held) not in kept:
        kept[seed, held] = _draws(world, pool, seed, held)
    return kept[seed, held].get((day, slot), ())


def has_come(state: State, world: World, visit: str) -> bool:
    """A visit of `visit`'s case family came to the counter earlier on this save: it wrote the family's request line into
    `State.said` as it arrived (`news.py`, `with_news_said`), which a customer who went by on a day the player skipped never
    did. The draw's gap reads the draw; what a return says reads the save."""
    return any(at == family_key(world.content, visit) and not (said == visit and day == state.day) for at, said, day in state.said)


def serve_hours(world: World, visit: str) -> int:
    """The hours a `Serve` of `visit` spends: `SERVE_HOURS` for an ordinary customer, else 0."""
    return SERVE_HOURS if is_customer(world, visit) else 0


def is_customer(world: World, beat: str) -> bool:
    """`beat` is one of the pool's visits."""
    pool = world.content.customers
    return pool is not None and beat in pool.visits
