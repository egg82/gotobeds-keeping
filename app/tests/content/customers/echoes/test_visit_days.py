"""A pool echo doesn't show on a day its villager comes to the counter (docs/decisions/counter.md, "An ordinary customer
let down is echoed"): for a pool visit or a placed beat, morning or afternoon, whatever the keeper does with the visit.
The echo waits: that day stays a day of its window and counts against the hold. Seed 6 brings Amos on days 16 and 19."""
from dataclasses import replace
from functools import cache

import pytest

from gotobeds_app import engine
from gotobeds_app.engine.counter.customers import coming
from gotobeds_app.engine.counter.lapsing.pool_echo import pool_scenes
from gotobeds_app.engine.counter.riding import rides
from gotobeds_app.engine.counter.order import slot_beats
from gotobeds_app.services import shipped
from tests.content.regulars.test_first_case import served

SEED = 6
AMOS, WILF, ECHOES = "amos_ache_stiff", "wilf_cough_dry", ("echo_amos_left_1", "echo_wilf_left_1")
SERIOUS, FESTERED = "amos_hands_festered", "echo_amos_festered_left_1"
HARMED_ECHO = "echo_ivy_foxglove_harmed"


@cache
def _world() -> engine.World:
    return shipped().world()


def _before(world: engine.World, day: int) -> int:
    return max(d.day for d in world.content.days.played if d.day < day)


def _enter(day: int, *down: tuple[str, str, int], world: engine.World | None = None, **fields: object) -> engine.State:
    """The morning of played day `day`, entered from the night of the played day before it, with `down` let down."""
    w = _world() if world is None else world
    night = replace(engine.new_game(SEED, w), day=_before(w, day), slot=engine.Slot.NIGHT, let_down=down, **fields)
    state = engine.apply(night, engine.EndSlot(), w)
    assert (state.day, state.slot) == (day, engine.Slot.MORNING)
    return state


def _shown(state: engine.State, world: engine.World | None = None) -> tuple[str, ...]:
    """The pool echoes that come to the counter over the rest of the day, every beat let go by."""
    w, day, out = _world() if world is None else world, state.day, list[str]()
    while state.day == day and state.slot is not engine.Slot.NIGHT:
        beat = engine.counter(state, w)
        out += [beat] if beat in pool_scenes(w) else []
        state = engine.apply(state, engine.Next() if beat else engine.EndSlot(), w)
    return tuple(out)


def _visits(day: int, who: str, world: engine.World | None = None) -> list[str]:
    w = _world() if world is None else world
    return [v for s in (engine.Slot.MORNING, engine.Slot.AFTERNOON) for v in coming(w, SEED, day, s)
            if w.content.visit_by_id[v].villager == who]


def test_the_control_an_echo_shows_on_a_day_its_villager_does_not_come() -> None:
    assert _visits(23, "amos") == [] and _shown(_enter(23, (AMOS, "left", 19))) == ("echo_amos_left_1",)


@pytest.mark.parametrize(("condition", "remedy"), [("festered", "yarrow"), ("chapped", "goose_fat")], ids=["served", "promised"])
def test_no_echo_on_the_morning_of_a_pool_visit_served_or_promised(condition: str, remedy: str) -> None:
    """Amos's chapped hands on day 46: yarrow is handed over, a goose-fat rub with none on the shelf is owed."""
    [visit] = _visits(46, "amos")
    state = replace(_enter(46, (AMOS, "left", 44)), stock=())
    while engine.counter(state, _world()) != visit:
        state = engine.apply(state, engine.Next(), _world())
    served = engine.apply(state, engine.Serve(visit, condition, remedy), _world())
    assert [o.visit for o in served.ledger if o.promised] == ([visit] if remedy == "goose_fat" else [])
    assert _shown(served) == ()


def test_no_echo_on_the_morning_of_a_pool_visit_refused_and_the_next_free_day_has_it() -> None:
    assert _visits(16, "amos") and _visits(19, "amos") and not _visits(23, "amos")
    assert [_shown(_enter(d, (AMOS, "left", 12))) for d in (16, 19, 23)] == [(), (), ("echo_amos_left_1",)]


def test_no_echo_on_the_morning_before_an_afternoon_pool_visit() -> None:
    world = _world()
    days = world.content.days
    later = tuple(replace(d, customers={engine.Slot.AFTERNOON: n}) if d.day == 16 and (n := d.customers[engine.Slot.MORNING]) else d
                  for d in days.played)
    moved = replace(world, content=replace(world.content, days=replace(days, played=later)))
    assert coming(moved, SEED, 16, engine.Slot.MORNING) == () and _visits(16, "amos", moved)
    assert _shown(_enter(16, (AMOS, "left", 12), world=moved), moved) == ()


def test_no_echo_on_the_morning_before_an_afternoon_beat_of_theirs() -> None:
    """Day 19 places Wilf's knot that afternoon, and the pool leaves him out that day."""
    state = _enter(19, (WILF, "left", 16))
    assert "wilf_knot" in slot_beats(state, _world(), 19, engine.Slot.AFTERNOON) and _visits(19, "wilf") == []
    assert _shown(state) == ()


def test_a_beat_of_theirs_that_does_not_come_holds_nothing_off() -> None:
    """Day 58 places two scenes with Josiah, each waiting on what became of Jory."""
    down = ("josiah_tooth_wind", "left", 54)
    assert _visits(58, "josiah") == []
    assert len(_shown(_enter(58, down))) == 1
    assert _shown(_enter(58, down, results=(("jory_knocks", "jory_sleeps"),))) == ()


@pytest.mark.parametrize("result", ["left", "missed"])
def test_a_serious_echo_waits_out_a_visit_day_and_still_comes(result: str) -> None:
    """A protected ending has no end to its window: Amos's festered hands, let down on day 12, echo on the first day he
    does not come, and on a free day long after the hold."""
    down = (SERIOUS, result, 12)
    scene = {"left": "echo_amos_festered_left_1", "missed": "echo_amos_festered_missed_1"}[result]
    assert [_shown(_enter(d, down)) for d in (16, 19, 23)] == [(), (), (scene,)]
    assert _visits(46, "amos") and _visits(47, "amos") == [] and _shown(_enter(47, down)) == (scene,)


def test_a_harmed_echo_waits_out_a_visit_day_and_still_comes() -> None:
    """Ivy's reply that harmed is echoed the same way: not on a day Ivy comes, on a day she does not."""
    down = ("ivy_ankles_standing_harvest", "harmed", 12)
    days = [d.day for d in _world().content.days.played if d.day > 12]
    came = next(d for d in days if _visits(d, "ivy"))
    free = next(d for d in days if d > came and not _visits(d, "ivy"))
    assert _shown(_enter(came, down)) == () and _shown(_enter(free, down)) == (HARMED_ECHO,)


def test_a_serious_echo_after_a_morning_pool_visit_of_the_villager() -> None:
    """The shape seen in play: Amos is served in the morning, and his serious echo does not follow on the next card."""
    state = _enter(16, (SERIOUS, "left", 12))
    [visit] = _visits(16, "amos")
    state = served(state, visit, False)
    assert _shown(state) == ()


def test_the_answer_does_not_change_over_the_day() -> None:
    """Whether an echo rides is the same at every step of a day with the villager's visit, whatever the keeper does with it,
    since a result written mid-day can move a later visit's `when`."""
    world, state = _world(), _enter(16, (AMOS, "left", 12))
    seen = {rides(state, world, 16)}
    while state.day == 16 and state.slot is not engine.Slot.NIGHT:
        beat = engine.counter(state, world)
        state = engine.apply(state, engine.Next() if beat else engine.EndSlot(), world)
        seen.add(rides(state, world, 16)) if state.day == 16 else None
    assert len(seen) == 1
