"""What the ending-scene search (`endings.py`) plays toward each scene of the endings' close (`engine/endings/close.py`): a
finale group plays the first of its scenes that holds and the pool is capped, so a scene comes only when it shows in the
played ending, not when its `when` holds. No day places these scenes, so `closings` reads them off the close itself.

The candidates, in order: with nothing let go for the cap, then with the visits let go that bring a scene ahead of this one
and cost no years, then with all of those let go (a marsh scene tries the second first, since its walk needs the years);
for each, every route on file to an ending the scene can close; for each, the scene's conditions steered by their first
states, then by their other ways (`alternatives.py`), then by each again with the patrons they ask held at the bond, so
one asked about does not become the one the ending is about.

- The marsh: the working that brings the years to the limit held back until the last visit the scene waits on has come,
  then taken as soon as it is offered; then with every ask that costs years taken as well.
- A band of years spent: only as many workings paid in years as reach it, then also staying up on every free night, so
  sleep colours the ending.
- Ebba at the back step: every forgetting taken first, which brings her nearer."""

from collections.abc import Iterator
from dataclasses import dataclass

from gotobeds_app.content import Library
from gotobeds_app.engine import YEARS_BANDS, Visit, When, World, when_of
from gotobeds_app.engine.endings.fixed import fate_routes

from ..branches.check import together
from ..branches.floor import visits_behind
from ..branches.placed import LET_GO, placed_days
from ..branches.routes import Route, load_routes
from ..branches.steer import Aim
from ..branches.trust import bond_aims
from .alternatives import alternatives
from .leanings import FREE, Candidate

Aims = tuple[Aim, ...]


@dataclass(frozen=True)
class Closing:
    scene: str
    day: int
    """The content's ending day."""
    when: When
    skip: frozenset[str]
    """The endings its group leaves out."""
    ahead: tuple[str, ...]
    """What the pool scenes ahead of it wait on and it does not: let go, they leave it a place under the cap."""


def _when(world: World, scene: str) -> When:
    when = when_of(world, scene)
    assert when is not None, f"{scene} closes an ending and waits on none"
    return when


def _beats(world: World, scenes: tuple[str, ...]) -> list[str]:
    """The beats `scenes` wait on, and the visits that write a patron's fate one waits on."""
    out: list[str] = []
    for c in (c for s in scenes for c in _when(world, s).conditions):
        out += [c.beat] if c.beat is not None else sorted(visits_behind(world, list(fate_routes(world, c.fate)))) if c.fate else []
    return out


def closings(world: World) -> tuple[Closing, ...]:
    """Every scene of the close, in data order."""
    endings = world.content.endings
    if endings is None or endings.close is None:
        return ()
    out, ahead = list[Closing](), list[str]()
    for groups, pool in ((endings.close.finale, False), (endings.close.pool, True)):
        for g in groups:
            for i, s in enumerate(g.scenes):
                before = dict.fromkeys((*ahead, *_beats(world, g.scenes[:i]))) if pool else {}
                own = set(_beats(world, (s,)))
                out.append(Closing(s, endings.day, _when(world, s), frozenset(g.skip), tuple(b for b in before if b not in own)))
            ahead += _beats(world, g.scenes) if pool else []
    return tuple(out)


def _costly(visit: Visit) -> bool:
    """A reply of `visit` owes a keeping or a calling back, paid in years."""
    return any(r.works is not None or r.calls is not None for r in visit.on_outcome.values())


def _owing(world: World, field: str) -> Aims:
    """Each visit with a reply owing `field`'s night work, aimed at the first."""
    return tuple((v.id, o) for v in world.content.visits
                 for o in [next((o for o, r in v.on_outcome.items() if getattr(r, field) is not None), None)] if o)


def _let_go(world: World, beats: tuple[str, ...], paid: bool) -> Aims:
    """The visits among `beats`, and their second chances, let go; those that can cost years only when `paid`."""
    again = world.content.second_chance
    visits = [v for b in beats for x in (b, again.get(b)) if x is not None and (v := world.content.visit_by_id.get(x)) is not None]
    return tuple((v.id, LET_GO[v.kind]) for v in visits if paid or not _costly(v))


def _over(*layers: Aims) -> Aims:
    """The layers as one schedule: a visit takes the aims of the first layer naming it."""
    out, named = list[Aim](), set[str]()
    for layer in layers:
        out += [a for a in layer if a[0] not in named]
        named |= {b for b, _ in layer}
    return tuple(out)


def _released(world: World, when: When) -> Aims:
    """For each ring `when` waits on released, the replies owing its releasing."""
    rings = {c.ring for c in when.conditions if c.ring is not None and "released" in c.states}
    return tuple((v.id, o) for v in world.content.visits for o, r in v.on_outcome.items()
                 if r.releases is not None and world.releases[r.releases].ring in rings)


def _heads(library: Library, c: Closing, steer: list[When]) -> list[Aims]:
    """The scene's conditions steered, each way the module's docstring names."""
    world, days = library.world(), placed_days(library.world())
    heads = [(*_released(world, c.when), *h)
             for h in (together(world, [(q, q.states[0]) for q in steer], c.day), *alternatives(library, steer, c.day))]
    patrons = {v.id for v in world.content.villagers if v.role == "patron"}
    asked = [v for q in steer if (v := world.content.visit_by_id.get(q.beat or "")) is not None and v.villager in patrons]
    bond = tuple(a for v in asked for a in bond_aims(world, v.villager, days[v.id] - 1))
    own = {q.beat for q in steer}
    return [*heads, *(_over(tuple(a for a in h if a[0] in own), bond, h) for h in heads if bond)]


def _walking(world: World, route: Route, head: Aims, clear: Aims, after: int, own: set[str]) -> Iterator[Candidate]:
    """A marsh scene's candidates on one route, the last working held back until day `after`."""
    years = (*_owing(world, "works"), *_owing(world, "calls"))
    costly = {b for b, _ in years}
    asks = _over(tuple(a for a in head if a[0] in own), clear, tuple(a for a in route.aims if a[0] in costly), years, head, route.aims)
    for aims in (_over(head, clear, route.aims), asks):
        yield from (Candidate(aims, walks=day, late=route.late) for day in dict.fromkeys((after, 0)))


def close_candidates(library: Library, c: Closing, to: frozenset[str]) -> Iterator[Candidate]:
    """Each candidate toward `c`, in search order, over the routes to the endings `to`."""
    world, days = library.world(), placed_days(library.world())
    endings = world.content.endings
    marsh = endings is not None and any(e.id in to and e.kind == "marsh" for e in endings.endings) and len(to) == 1
    steer = [q for q in c.when.conditions if not q.on_ending and q.hold is None and q.ring is None and q.years is None]
    own = {q.beat for q in steer if q.beat is not None}
    after = max((days[b] for b in own if b in days), default=0)
    band = next((q.states[0] for q in c.when.conditions if q.years == "spent"), None)
    step = any(q.hold == "post" and set(q.states) == {"step"} for q in c.when.conditions)
    burnt = _owing(world, "forgets") if step else ()
    clears = list(dict.fromkeys(((), _let_go(world, c.ahead, False), _let_go(world, c.ahead, True))))
    if marsh:
        clears = [*clears[1:2], *clears[:1], *clears[2:]]
    heads = _heads(library, c, steer)
    for clear, route, head in ((x, r, h) for x in clears for r in load_routes(world) if r.to in to - c.skip for h in heads):
        aims = _over(head, clear, burnt, route.aims)
        if marsh:
            yield from _walking(world, route, head, clear, after, own)
        elif band is not None:
            most = [b for b, _ in YEARS_BANDS].index(band)
            yield from (Candidate(aims, pays=most, stays=s, late=route.late) for s in (None, FREE))
        else:
            yield Candidate(aims, late=route.late)
