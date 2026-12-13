"""Each patron's trust in the shopkeeper (docs/systems/engine.md, "Patrons"; docs/decisions/trust.md, "Per-patron trust, no
global meter"). Only a villager whose `role` is `"patron"` keeps trust; anyone else's visits move nothing.

Trust moves when a patron's visit ends, by what the work met (`Reply.meets`): concluding it, by a serve that needs no
further work, a hand-over or a threading, keeps the promise and adds `worth(reply)`, `TRUST_FOR[meets]` unless the reply
sets its own `trust`, so fixing the real problem, said aloud in the reply, earns more than doing what was asked. A promise broken (an owed commission lapsing on its due
day) adds `BROKEN_PROMISE`. A visit let go unserved was never promised, so its lapse moves nothing: neglect changes
what a patron says, never their trust. The numbers are tuning placeholders, not yet playtested.

Trust stands in a band (`BANDS`, read by `band`): content keys a patron's effects on the band, never on the number
(a `when` on `trust`, `passing/beat_state.py`). Trust at `BOND` or more is an earned bond, and it has a floor (design
doc, "Consequences"): once a patron's trust reaches `BOND`, a broken promise lowers it no further than `BOND`. No peak
is stored: every fall goes through `_move`, so trust that has reached `BOND` stays there by induction.

Who asked (story bible, "Never asked, never owed"): when the shop promises a keeping, the reply's `asker` is recorded
on `State.asked` with the ring. A villager who never asked for one is untied, which later beats read through
`never_asked`, and a `when` on `asked` through `asking`; the shopkeeper asking in their place (`"shop"`) leaves
them so."""

from ..content import Reply, Visit
from ..state import State, replace
from ..world import World

TRUST_FOR: dict[str, int] = {"real_problem": 2, "request": 1, "neither": 0}
BROKEN_PROMISE = -1
BOND = 3
"""Trust at or above it is an earned bond: the `"close"` band, and the floor a broken promise cannot take it under."""
BANDS = ("wary", "even", "close")
"""Every band, lowest first: `"wary"` below 0, `"even"` from 0 to under `BOND`, `"close"` from `BOND`."""


def worth(reply: Reply) -> int:
    """What `reply` concluding earns its patron: its own `trust` when it sets one, else what it `meets` is worth."""
    return reply.trust if reply.trust is not None else TRUST_FOR[reply.meets]


def trust(state: State, villager: str) -> int:
    return dict(state.trust).get(villager, 0)


def band(state: State, villager: str) -> str:
    """The band `villager`'s trust stands in (`BANDS`)."""
    t = trust(state, villager)
    return "wary" if t < 0 else "close" if t >= BOND else "even"


def _patron(world: World, villager: str) -> bool:
    return any(v.id == villager and v.role == "patron" for v in world.content.villagers)


def _move(state: State, world: World, villager: str, by: int) -> State:
    if by == 0 or not _patron(world, villager):
        return state
    counts = dict(state.trust)
    now = counts.get(villager, 0)
    counts[villager] = max(now + by, BOND) if now >= BOND else now + by
    return replace(state, trust=tuple(sorted(counts.items())))


def kept(state: State, world: World, visit: Visit, reply: Reply) -> State:
    """`state` after `visit` concluded with `reply`'s work: the trust of `reply.credits`, else of the visit's villager,
    moves by what it met."""
    return _move(state, world, reply.credits or visit.villager, worth(reply))


def record_asker(state: State, ring: str, asker: str) -> State:
    """`state` with `asker` recorded as having asked for the keeping `ring`."""
    return replace(state, asked=(*state.asked, (ring, asker)))


def never_asked(state: State, villager: str) -> bool:
    """`villager` has asked for no keeping the shop promised."""
    return all(asker != villager for _, asker in state.asked)


ASKED_STATES = ("never", "asked")
"""Where a villager stands for a `when` on `asked`: `"never"` while `never_asked`, else `"asked"`."""


def asking(state: State, villager: str, ring: str | None = None) -> str:
    """`villager`'s state among `ASKED_STATES`; with `ring`, whether they asked for that keeping alone."""
    asked = any(asker == villager and ring in (None, r) for r, asker in state.asked)
    return "asked" if asked else "never"


def broken(state: State, world: World, visit: Visit) -> State:
    """`state` after the work promised to `visit` lapsed undone."""
    return _move(state, world, visit.villager, BROKEN_PROMISE)
