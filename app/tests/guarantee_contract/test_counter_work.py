"""Counter work taken on from the wall (docs/decisions/principles.md, "Every shown number comes true"): a diagnosis let go
for later and served on its due day owes a remedy that only a counter slot can make. Served in the afternoon, the fork
finishes it; served that night with none on the shelf, it is refused `no_counter_time`, since no counter slot is left
before it falls due."""
from dataclasses import replace
from typing import Any

from gotobeds_app.engine import Next, Serve, State, World, apply, content_from_data, new_game
from gotobeds_app.sim.guarantee import check_accepted
from tests.sim_contract.lib import library
from tests.visits_contract.build import calendar, cases, content_data, day_of, refusal, to_slot

LIB = library()


def _world() -> World:
    """`d_one` on day 1's morning, due a day later, its cure owing a brew made from salt."""
    data: dict[str, Any] = content_data([(1, day_of(["d_one"]))])
    data["remedies"].append({"id": "brew", "name": "Brew", "source": "draft"})
    data["recipes"] = [{"id": "brew", "inputs": {"salt": 1}, "hours": [1], "makes": "brew",
                        "known_from": {"day": 1, "slot": "morning"}, "source": "draft"}]
    visit = next(v for v in data["visits"] if v["id"] == "d_one")
    visit["on_outcome"] = {"cured_a": {"meets": "real_problem", "line": "l_out", "hands_over": "brew"}}
    return World(calendar(), content_from_data(data), cases())


def _left_for_later(w: World, slot: str) -> State:
    """`d_one` let go at the counter, its commission left on the wall, then `slot` of its due day with salt in stock."""
    state = apply(new_game(1, w), Next(), w)
    return replace(to_slot(state, w, 2, slot), stock=(("salt", 1),))


def test_counter_work_served_from_the_wall_with_a_counter_slot_left_is_finished() -> None:
    w = _world()
    before = _left_for_later(w, "afternoon")
    assert check_accepted(before, apply(before, Serve("d_one", "c1", "r1"), w), LIB, w) == []


def test_counter_work_served_on_its_due_night_with_none_on_the_shelf_is_refused() -> None:
    w = _world()
    assert refusal(_left_for_later(w, "night"), Serve("d_one", "c1", "r1"), w) == "no_counter_time"


def test_counter_work_served_on_its_due_night_with_one_on_the_shelf_is_taken_and_finished() -> None:
    w = _world()
    before = replace(_left_for_later(w, "night"), stock=(("brew", 1),))
    assert check_accepted(before, apply(before, Serve("d_one", "c1", "r1"), w), LIB, w) == []
