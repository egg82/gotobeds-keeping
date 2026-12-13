"""The other ways a scene's conditions can be steered, beside the first state of each (`check.together`), for the
ending-scene search (`endings.py`). A condition's options, in order:

- on a beat: each state it names, a result a reply leaves behind (a threading's hold, a releasing's) through each reply
  that can leave it, since the first such reply can rule out the rest of the route (a keeping Bryony asks for keeps her
  sundew offer away, one the shop asks for in her place does not);
- on a patron's terms: each of their visits before the scene that offers a term of that kind (only the `job` named, when
  one is), latest first, through each reply offering it, the term then taken there, and for a secret (offered only
  while unwritten) nothing taken on their earlier terms jobs;
- on anything else steerable: its first state alone.

The k-th alternative takes each condition's k-th option, or its last when it has fewer, so the alternatives grow with
the longest list of options and never as their product."""

from gotobeds_app.content import Library
from gotobeds_app.engine import When, World

from ..branches.check import aims as chain
from ..branches.check import together
from ..branches.placed import placed_before
from ..branches.routes import UNSERVED
from ..branches.steer import Aim, results_left
from ..branches.terms import PREFIX, SPARE


def _beat_options(library: Library, c: When) -> list[tuple[Aim, ...]]:
    world = library.world()
    visit = next(v for v in world.content.visits if v.id == c.beat)
    out: list[tuple[Aim, ...]] = []
    for state in c.states:
        up = chain(world, visit.id, state)
        if state in visit.on_outcome or state in UNSERVED:
            out.append(up)
            continue
        out += [((visit.id, o), *up[1:]) for o, r in visit.on_outcome.items() if state in results_left(library, o, r)]
    return out or [chain(world, visit.id, c.states[0])]


def _terms_options(world: World, c: When, day: int) -> list[tuple[Aim, ...]]:
    kind = c.states[0]
    jobs = [v for v in placed_before(world, c.terms or "", day - 1) if any(r.terms for r in v.on_outcome.values())]
    return [((v.id, o), (v.id, PREFIX + kind), *((e.id, PREFIX + SPARE) for e in jobs[:i] if kind == "secret"))
            for i, v in reversed(list(enumerate(jobs))) if c.job in (None, v.id)
            for o, r in v.on_outcome.items() if any(t.kind == kind for t in r.terms)]


def _options(library: Library, c: When, day: int) -> list[tuple[Aim, ...]]:
    world = library.world()
    if c.beat is not None and any(v.id == c.beat for v in world.content.visits):
        return _beat_options(library, c)
    if c.terms is not None:
        return _terms_options(world, c, day) or [together(world, [(c, c.states[0])], day)]
    return [together(world, [(c, c.states[0])], day)]


def alternatives(library: Library, conds: list[When], day: int) -> list[tuple[Aim, ...]]:
    """The aims of each alternative to steering `conds` by their first states, apart from that one, in order; the
    aims on asking go first and those on terms last, as `check.together` orders them."""
    world = library.world()
    ordered = sorted(conds, key=lambda c: (c.asked is None, c.terms is not None))
    options = [_options(library, c, day) for c in ordered]
    first = together(world, [(c, c.states[0]) for c in conds], day)
    out: list[tuple[Aim, ...]] = []
    for k in range(max((len(o) for o in options), default=0)):
        aims = tuple(a for o in options for a in o[min(k, len(o) - 1)])
        if aims != first and aims not in out:
            out.append(aims)
    return out
