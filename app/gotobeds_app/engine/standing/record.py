"""The counter's record (docs/decisions/endings.md, "The counter's record"): how the year at the front counter went, read
whole from fields every save already holds, so nothing new is stored.

A serve is a row of `State.diagnosed` on a visit with a case, ordinary customer or patron; it is right when the reply its
outcome comes to meets the real problem (`Reply.met`), and wrong otherwise. A broken promise is a yes the shop did not
deliver: an ordinary customer's promise let go or lapsed (`State.let_down`, `"let_go"` or `"none"`), or a patron's
promise that lapsed (`lapsed.py`; a patron's promise let go records `"none"` too). A visit turned away or declined
promised nothing and is not counted. Ask picks and trades are not serves.

The band is `"poor"` when under `POOR_RIGHT` percent of serves were right or at least `POOR_BROKEN` promises broke,
`"kept"` when there was at least one serve, at least `KEPT_RIGHT` percent of them right, and at most `KEPT_BROKEN`
broke, and `"mixed"` otherwise. A poor record carries the edge it tripped as its `cause`: `"wrong"` (the remedies),
`"broken"` (the promises) or `"both"`; any other band's cause is `"none"`. With no serves the share right is unmeasured,
not whole: nothing is wrong, so only the promises can make it poor, and nothing earns it kept, so it is mixed.

`KEPT_BROKEN` is a calibration, measured over the simulator's reference players (#1089): it sits above what the designed
squeezes cost a near-perfect player (the diligent player's 1 to 4 broken are the week-1 camphor squeeze and the one
mustard lot), with a margin. It is not set at the luckiest seed."""

from dataclasses import dataclass

from ..state import State
from ..world import World
from .lapsed import lapsed_promise

RECORD_BANDS = ("poor", "mixed", "kept")
"""The counter's record, worst first: what a `when` on `{"record": "counter"}` names."""
CAUSES = ("none", "wrong", "broken", "both")
"""Why the record is poor: what a `when` on `{"record": "cause"}` names; `"none"` for a record that is not."""
RECORDS = {"counter": RECORD_BANDS, "cause": CAUSES}
"""What a `when` on `record` may read, each with the states it stands in."""
KEPT_RIGHT = 75
"""The least share of serves right, in percent, of a kept record."""
KEPT_BROKEN = 5
"""The most promises broken in a kept record."""
POOR_RIGHT = 50
"""A share of serves right, in percent, under which the record is poor."""
POOR_BROKEN = 8
"""Promises broken at which the record is poor."""


@dataclass(frozen=True)
class Record:
    serves: int
    right: int
    broken: int

    @property
    def cause(self) -> str:
        """Which of `CAUSES` made it poor, or `"none"`."""
        wrong = self.right * 100 < POOR_RIGHT * self.serves
        broken = self.broken >= POOR_BROKEN
        return CAUSES[wrong + 2 * broken]

    @property
    def band(self) -> str:
        """One of `RECORD_BANDS`."""
        if self.cause != "none":
            return "poor"
        kept = self.serves >= 1 and self.right * 100 >= KEPT_RIGHT * self.serves and self.broken <= KEPT_BROKEN
        return "kept" if kept else "mixed"


def record(state: State, world: World) -> Record:
    """The counter's record so far."""
    serves = right = 0
    for visit, condition, remedy in state.diagnosed:
        found = world.content.visit_by_id.get(visit)
        if found is None or found.case is None:
            continue
        reply = found.on_outcome.get(world.cases[found.case].serve(condition, remedy))
        serves += 1
        right += reply is not None and reply.met
    pool = world.content.customers.visits if world.content.customers is not None else frozenset[str]()
    ordinary = sum(result in ("none", "let_go") for _, result, _ in state.let_down)
    patron = sum(lapsed_promise(state, world, v) is not None for v in {v for v, _ in state.results if v not in pool})
    return Record(serves, right, ordinary + patron)


def record_state(state: State, world: World, reading: str) -> str:
    """Where a `when` on `record` stands: the band for `"counter"`, the cause for `"cause"`."""
    found = record(state, world)
    return found.cause if reading == "cause" else found.band
