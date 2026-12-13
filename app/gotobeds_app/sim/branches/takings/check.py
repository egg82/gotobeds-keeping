"""Cobb's taking keeps every patron and every ending a route (#967; docs/decisions/marsh.md, "The notice takes what the
weighing wrote"): the notice takes every unit of the rare item the last weighing wrote, so for each rare item the weighing
can write, every patron's way and every ending that a route reaches (`floor.py`'s targets) must still be reached by some
route played with that item never on the shelves. Never holding it at all is more than any taking can do (a taking
empties the shelves of it on one Thursday, and stock comes in again after), so a target kept here is kept under every
taking. The routes played are those on file (`routes.json`) and this check's own (`takings/routes.json`), which hold each
rare item at a weighing.

Each item's report names every route it closes: the targets, ways or endings, the route reached as shipped and not with
the item struck, and the aims (visit and state) it met as shipped and not struck. It fails when a way or an ending is
left with no route; when no route's weighing writes the item down, so the check never saw it held; and when a route marked
`control` for the item is not closed by it, so the check cannot see a closing at all.

The item is kept off the shelves by playing the routes against the content with every way it comes in struck out: none on
hand on day one, none in what a sourcing brings, a trade offers, a reply pays or a term brings. Those runs check no
invariant, since the content they play is not the shipped one; the floor checks the routes' own runs."""

import json
from dataclasses import dataclass, replace
from pathlib import Path

from gotobeds_app.content import Library
from gotobeds_app.engine import Content, World

from ...run import Failure, play
from ...violation import ROUTE_FLOOR, Violation
from ..floor import LEG_SEED, reached, targets
from ..pool import Forked
from ..routes import Route, bad_aims, load_routes, route_player
from ..terms import PREFIX
from ...sweep.shard import mine, pick

ROUTES_FILE = Path(__file__).with_name("routes.json")
"""This check's own routes: `routes.py`'s shape, and `"control"?: ingredient id` (with that item struck, this route must
be reported closed)."""
WEIGHING = "cobb_weighs"

_STRUCK: dict[str, Library] = {}
"""Each worker's library with an item struck out, built once per item."""


@dataclass(frozen=True)
class Played:
    """What one route's run did."""
    reached: frozenset[str]
    met: frozenset[tuple[str, str]]
    """The route's aims recorded as results."""
    wrote: frozenset[str]
    """What its weighings wrote down."""


@dataclass(frozen=True)
class Closed:
    route: str
    targets: tuple[str, ...]
    aims: tuple[str, ...]
    """`visit:state` for each aim met as shipped and not with the item struck."""


@dataclass(frozen=True)
class Taking:
    item: str
    kept: tuple[tuple[str, int], ...]
    """Each target (a patron's way or an ending) some route reaches as shipped, and how many routes still reach it with the
    item struck."""
    closed: tuple[Closed, ...]
    written_by: tuple[str, ...]
    """The routes whose weighing wrote the item down as shipped."""
    blind: tuple[str, ...]
    """The control routes for this item that it did not close."""

    @property
    def failures(self) -> tuple[Failure, ...]:
        out = [f"{target} reached by no route with {self.item} never held, so Cobb's notice could take its last route"
               for target, kept in self.kept if kept == 0]
        if not self.written_by:
            out.append(f"no route's weighing writes {self.item} down, so the check never sees what taking it closes")
        out += [f"control route {r} is not closed with {self.item} struck, so the check cannot see a closing" for r in self.blind]
        return tuple(Failure(0, "takings", Violation(ROUTE_FLOOR, d), ()) for d in out)


def rare_items(world: World) -> tuple[str, ...]:
    """The ingredients the weighing can write, in its order."""
    order = sorted((i for i in world.content.ingredients if i.rare is not None), key=lambda i: i.rare or 0)
    return tuple(i.id for i in order)


def shard_items(world: World) -> tuple[str, ...]:
    """The rare items this shard of a split floor judges (`sweep/shard.py`), each in one shard."""
    items = rare_items(world)
    return tuple(pick(items, mine([(LEG_SEED, f"taking:{i}") for i in items])))


def own_routes(world: World, path: Path = ROUTES_FILE) -> tuple[tuple[Route, ...], dict[str, str]]:
    """This check's routes, and the control item of each route that names one, by route name."""
    data = json.loads(path.read_text())
    return load_routes(world, path), {str(r["name"]): str(r["control"]) for r in data["routes"] if "control" in r}


def bad_own_aims(library: Library, route: Route) -> list[str]:
    """`bad_aims`, less the aims the steered player also plays that the routes on file never name: a term kind one of
    the visit's replies offers (`terms.py`), and the outcome of a calling back one of its replies owes."""
    world = library.world()
    visits = world.content.visit_by_id

    def plays(beat: str, state: str) -> bool:
        replies = visits[beat].on_outcome.values() if beat in visits else ()
        kinds = {PREFIX + t.kind for r in replies for t in r.terms}
        called = {library.callings[r.calls].case.outcome for r in replies if r.calls is not None and r.calls in library.callings}
        return state in kinds | called
    return [a for a in bad_aims(world, route) if not plays(*a.split(":", 1))]


def _pairs(pairs: tuple[tuple[str, int], ...], item: str) -> tuple[tuple[str, int], ...]:
    return tuple(p for p in pairs if p[0] != item)


def struck(content: Content, item: str) -> Content:
    """`content` with every way `item` reaches the shelves struck out."""
    visits = tuple(replace(v, offers=tuple(x for x in v.offers if x != item), on_outcome={
        k: replace(r, pays=_pairs(r.pays, item), terms=tuple(replace(t, brings=_pairs(t.brings, item)) for t in r.terms))
        for k, r in v.on_outcome.items()}) for v in content.visits)
    return replace(content, visits=visits,
                   ingredients=tuple(replace(i, on_hand=0) if i.id == item else i for i in content.ingredients),
                   sourcing=tuple(replace(s, brings=_pairs(s.brings, item)) for s in content.sourcing))


def _library(library: Library, item: str | None) -> Library:
    if item is None:
        return library
    if item not in _STRUCK:
        _STRUCK[item] = replace(library, content=struck(library.content, item))
    return _STRUCK[item]


def _played(library: Library, job: tuple[Route, str | None, int]) -> Played:
    """The route's run, with `item` never held when given."""
    route, item, day = job
    lib = _library(library, item)
    world = lib.world()
    state = play(lib, 1, f"taking:{item or '-'}:{route.to}:{route.name}", day, using=route_player(route), checked=False).state
    results = set(state.results)
    return Played(frozenset(t for t in targets(world) if reached(world, state, t)), frozenset(a for a in route.aims if a in results),
                  frozenset(x for s, x in state.results if s == WEIGHING and x != "seen"))


def judged(item: str, routes: tuple[Route, ...], shipped: list[Played], gone: list[Played], controls: dict[str, str]) -> Taking:
    kept = sorted({t for p in shipped for t in p.reached})
    closed = tuple(Closed(r.name, tuple(sorted(s.reached - g.reached)), tuple(f"{b}:{a}" for b, a in r.aims if (b, a) in s.met - g.met))
                   for r, s, g in zip(routes, shipped, gone, strict=True) if s.reached - g.reached or s.met - g.met)
    shut = {c.route for c in closed}
    return Taking(item, tuple((t, sum(1 for p in gone if t in p.reached)) for t in kept), closed,
                  tuple(r.name for r, s in zip(routes, shipped, strict=True) if item in s.wrote),
                  tuple(n for n, x in controls.items() if x == item and n not in shut))


def check_takings(library: Library, items: tuple[str, ...] | None = None,
                  routes: tuple[tuple[Route, ...], dict[str, str]] | None = None,
                  day: int | None = None, jobs: int = 1) -> tuple[Taking, ...]:
    """One `Taking` per item (of `items`, else every rare item), over `routes` with their controls (else the routes on
    file and this check's own). `day`, when given, ends every run on that day in place of the morning after the ending
    day."""
    world = library.world()
    if routes is None:
        own, controls = own_routes(world)
        routes = ((*load_routes(world), *own), controls)
    played, controls = routes
    items = rare_items(world) if items is None else items
    end = day if day is not None else (world.content.endings.day if world.content.endings else 0) + 1
    order = (None, *items)
    with Forked(library, jobs) as pool:
        runs = pool.map(_played, [(r, x, end) for x in order for r in played])
    by = {x: runs[k * len(played):(k + 1) * len(played)] for k, x in enumerate(order)}
    return tuple(judged(x, played, by[None], by[x], controls) for x in items)
