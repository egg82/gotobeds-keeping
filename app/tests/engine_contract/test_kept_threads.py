"""The engine's kept readings under a live server (docs/engineering/shipping.md, "Shape: API first, one image, pods
split by what scales"): the api's sync handlers run on a thread pool, so two saves' states are read at once. Every
reading kept for a state must be that state's: two threads read two different states, interleaved and switching as often
as Python allows, and every answer is checked against the same reading of a copy of the state, which no cache has
seen."""

import sys
import threading
from dataclasses import replace

from gotobeds_app.engine import SLOT_HOURS, Open, Slot, State, reach, standing, way_patrons
from gotobeds_app.engine.counter.order import showing, slot_beats
from gotobeds_app.engine.day import ORDER
from gotobeds_app.engine.passing.empty import is_empty
from gotobeds_app.engine.passing.reach import to_come
from gotobeds_app.services import shipped

WORLD = shipped().world()
BEATS = tuple(v.id for v in WORLD.content.visits)
ROUNDS = 6


def _morning(day: int, **fields: object) -> State:
    return replace(State(seed=1, day=day, slot=Slot.MORNING, hours_left=SLOT_HOURS[Slot.MORNING], turn=0), **fields)


A = _morning(3)
B = _morning(16, results=((BEATS[0], "none"),), ledger=(Open(BEATS[1], 18),))


def _readings(state: State) -> tuple[object, ...]:
    return (tuple(standing(state, b) for b in BEATS),
            tuple(to_come(state, WORLD, b) for b in BEATS),
            tuple(slot_beats(state, WORLD, d, s) for d in range(state.day, state.day + 3) for s in ORDER),
            showing(state, WORLD),
            is_empty(state, WORLD),
            tuple(reach(state, WORLD, p) for p in way_patrons(WORLD)))


def test_two_saves_read_at_once_each_get_their_own_readings() -> None:
    expected = {id(s): _readings(replace(s)) for s in (A, B)}
    assert expected[id(A)] != expected[id(B)], "the two states must read differently, or a swap goes unseen"
    wrong: list[str] = []

    def read(order: tuple[State, ...]) -> None:
        for _ in range(ROUNDS):
            for s in order:
                if _readings(s) != expected[id(s)]:
                    wrong.append("A" if s is A else "B")

    before = sys.getswitchinterval()
    sys.setswitchinterval(1e-6)
    try:
        threads = [threading.Thread(target=read, args=(o,)) for o in ((A, B), (B, A), (A, A, B), (B, B, A))]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
    finally:
        sys.setswitchinterval(before)
    assert wrong == []
