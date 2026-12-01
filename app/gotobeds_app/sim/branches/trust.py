"""Trust branches: for each scene with a `trust`, placed on a played day, and for each band it names, a steered run plays
the patron's earlier visits so their trust lands in that band, and plays on to the day after the scene's day. The scene
must come (it can only come while the band holds), and every invariant holds on the way."""

from gotobeds_app.engine import TrustWhen, Visit, World

from .steer import Aim

_LET_GO = {"diagnosis": "none", "ask": "left"}
"""The aim that leaves a patron's visit unserved, by kind: it moves no trust."""


def trust_gated(world: World) -> tuple[tuple[str, int, TrustWhen], ...]:
    """Each scene with a `trust` that a played day places, with that day, in day then slot order."""
    gates = {s.id: s.trust for s in world.content.scenes if s.trust is not None}
    return tuple((b, d.day, gates[b]) for d in world.content.days.played for beats in d.beats.values() for b in beats
                 if b in gates)


def _placed_before(world: World, patron: str, day: int) -> tuple[Visit, ...]:
    days = {b: d.day for d in world.content.days.played for beats in d.beats.values() for b in beats}
    return tuple(v for v in world.content.visits
                 if v.villager == patron and v.kind in _LET_GO and days.get(v.id, day + 1) <= day)


def _best(visit: Visit) -> str:
    """The outcome that earns `visit`'s patron the most trust, or the let-go aim when no reply concludes on its own
    reply alone (a keeping's result is its threading's, which the steered player does not choose)."""
    order = ("real_problem", "request")
    found = [(order.index(r.meets), o) for o, r in visit.on_outcome.items() if r.meets in order and r.works is None]
    return min(found)[1] if found else _LET_GO[visit.kind]


def trust_aims(world: World, gate: TrustWhen, band: str, day: int) -> tuple[Aim, ...]:
    """Aims for the patron's visits placed on or before `day`: `"close"` serves each for the most trust; `"wary"`
    leaves the first that can owe work owed (so the promise lapses) and lets the rest go; `"even"` lets every one go."""
    visits = _placed_before(world, gate.patron, day)
    if band == "close":
        return tuple((v.id, _best(v)) for v in visits)
    owing = next((v.id for v in visits if band == "wary" and any(
        r.hands_over is not None or r.works is not None for r in v.on_outcome.values())), None)
    return tuple((v.id, "owed" if v.id == owing else _LET_GO[v.kind]) for v in visits)
