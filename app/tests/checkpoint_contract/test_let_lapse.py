"""Format 8 to 9 adds a wall ring's `let_lapse` (#963): a ring a recorded result chose to let give way is marked, unless it
was renewed since; every other ring is not, and nothing else of the state moves. The step's table is the content's."""
import json
from pathlib import Path
from typing import Any

from gotobeds_app import engine
from gotobeds_app.engine.state import Wire
from gotobeds_app.engine.stored import upgrades
from gotobeds_app.services import shipped

GOLDEN = Path(__file__).with_name("golden") / "8"


def _ring(ring: str, due: int) -> dict[str, object]:
    return {"called": None, "due": due, "holders": ["wat"], "off": [], "ring": ring, "settled": []}


def test_the_ring_chosen_is_marked_and_a_ring_renewed_since_is_not() -> None:
    raw: Any = json.loads(next(GOLDEN.glob("obliging-2-day40-end.json")).read_text())
    sedge = [_ring("sedge_ferry", 42), _ring("sedge_alms", 46), _ring("sedge_girl", 411)]
    planted: Wire = {**raw, "wall": [*raw["wall"], *sedge],
                     "results": [*raw["results"], ["wat_sedge_rings", "alms_lapse"], ["wat_sedge_rings", "girl_lapse"]]}
    got = upgrades.UPGRADES[8].run(planted)
    marked: Any = got["wall"]
    assert [(h["ring"], h["let_lapse"]) for h in marked] == [
        *((h["ring"], False) for h in raw["wall"]), ("sedge_ferry", False), ("sedge_alms", True), ("sedge_girl", False)]
    assert {k: v for k, v in got.items() if k != "wall"} == {k: v for k, v in planted.items() if k != "wall"}
    state = upgrades.state_from_stored(8, planted)
    assert [h.ring for h in state.wall if h.let_lapse] == ["sedge_alms"]


def test_the_steps_table_is_every_reply_the_content_lets_a_ring_give_way_by_with_its_hung_due_day() -> None:
    world = shipped().world()
    lapses = {(v.id, k): r.lapses for v in world.content.visits for k, r in v.on_outcome.items() if r.lapses is not None}
    assert {key: ring for key, (ring, _) in upgrades.LAPSES_AT_8.items()} == lapses
    [day] = [d.day for d in world.content.days.played if "wat_sedge_rings" in d.beats[engine.Slot.MORNING]]
    rings = {r.id: r for r in world.content.rings}
    for ring, due in upgrades.LAPSES_AT_8.values():
        assert world.calendar.next_on(day, *(rings[ring].due or (0, 0))) == due
