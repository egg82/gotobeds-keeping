"""Echoes of an ordinary customer let down (docs/decisions/counter.md, "An ordinary customer let down is echoed"): what
`State.let_down` records, the window a `when` on `pool` reads it on, and the caps. Seed 6's day-one customer is Amos with
a stiff ache, owed a mustard plaster when served."""
from dataclasses import replace
from functools import cache

from gotobeds_app import engine
from gotobeds_app.engine.content import PoolEchoes
from gotobeds_app.engine.counter.order import slot_beats
from gotobeds_app.engine.counter.lapsing.pool_echo import QUIET, ailment, dropped, pool_state, window
from gotobeds_app.services import shipped

AMOS = "amos_ache_stiff"
FIRST = (engine.Serve("bryony_gran_tired", "bryony_sleepless", "sleep_tea"), engine.Make("sleep_tea", "bryony_gran_tired"))
"""Day one's guided First, with Bryony still at the counter and Amos behind her."""


@cache
def _world() -> engine.World:
    return shipped().world()


def _rule(world: engine.World) -> PoolEchoes:
    assert world.content.customers is not None and world.content.customers.echoes is not None
    return world.content.customers.echoes


def _do(state: engine.State, world: engine.World, *commands: engine.Command) -> engine.State:
    for command in commands:
        state = engine.apply(state, command, world)
    return state


def _to_day(state: engine.State, world: engine.World, day: int) -> engine.State:
    while state.day < day:
        state = engine.apply(state, engine.EndSlot(), world)
    return state


def _refused(world: engine.World) -> engine.State:
    """Amos turned away at the counter on day one."""
    state = _do(engine.new_game(6, world), world, *FIRST, engine.Next())
    assert engine.counter(state, world) == AMOS
    return engine.apply(state, engine.Next(), world)


def _owing(world: engine.World) -> engine.State:
    """Amos served on day one and owed his plaster, none on the shelf."""
    state = _do(engine.new_game(6, world), world, *FIRST, engine.Next())
    held = state.stock
    bare = replace(state, stock=tuple(x for x in held if x[0] != "mustard_plaster"))
    return replace(engine.apply(bare, engine.Serve(AMOS, "stiffness", "mustard"), world), stock=held)


def test_a_day_one_refusal_echoes_on_the_first_played_day_from_three() -> None:
    world = _world()
    state = _refused(world)
    assert state.let_down == ((AMOS, "left", 1),)
    assert 2 in {d.day for d in world.content.days.played}, "control: day 2 is played, so only from_day keeps it quiet"
    assert window(world, 1, _rule(world), AMOS)[0] == 4 and pool_state(replace(state, day=2), world, "amos") == QUIET
    first, second = window(world, 1, _rule(world), AMOS)[:2]
    seen: list[str] = []
    morning = _to_day(state, world, first)
    while morning.day == first and (beat := engine.counter(morning, world)) is not None:
        seen.append(beat)
        morning = engine.apply(morning, engine.Next(), world)
    assert "amos_hands_chilblains" in seen and "echo_amos_left_1" not in seen, "Amos comes on day 4, so his echo waits (#1206)"
    morning, seen = _to_day(state, world, second), []
    while morning.day == second and (beat := engine.counter(morning, world)) is not None:
        seen.append(beat)
        morning = engine.apply(morning, engine.Next(), world)
    assert "echo_amos_left_1" in seen and morning.pool_echoes == (("echo_amos_left_1", second),)


def test_an_unreached_customer_records_nothing() -> None:
    world = _world()
    state = _do(engine.new_game(6, world), world, *FIRST)
    assert AMOS in slot_beats(state, world, 1, state.slot) and engine.counter(state, world) != AMOS
    gone = engine.apply(state, engine.EndSlot(), world)
    assert gone.let_down == () and all(b != AMOS for b, _ in gone.results)


def test_an_echo_let_go_unreached_as_its_slot_ends_stays_due() -> None:
    world = _world()
    morning = _to_day(_refused(world), world, 4)
    assert engine.counter(morning, world) != "echo_amos_left_1"
    ended = engine.apply(morning, engine.EndSlot(), world)
    assert ended.pool_echoes == () and all(b != "echo_amos_left_1" for b, _ in ended.results)
    assert "echo_amos_left_1" not in ended.passed and pool_state(replace(ended, day=5), world, "amos") == "left"


def test_the_end_of_slot_preview_lists_no_pool_echo_it_will_not_show() -> None:
    world = _world()
    morning = _to_day(_refused(world), world, 4)
    ahead = [a.beat for a in engine.preview_end_slot(morning, world).ahead]
    assert engine.counter(morning, world) in ahead, "control: the preview lists the beats ahead"
    assert "echo_amos_left_1" not in ahead


def test_a_let_go_promise_records_let_go_from_its_due_day() -> None:
    world = _world()
    owed = _owing(world)
    due = next(o.due for o in owed.ledger if o.visit == AMOS)
    assert engine.apply(owed, engine.LetItGo(AMOS), world).let_down == ((AMOS, "let_go", due),)


def test_a_lapsed_promise_records_none_and_a_later_let_go_neither_echoes_nor_hides_it() -> None:
    world = _world()
    owed = _owing(world)
    due = next(o.due for o in owed.ledger if o.visit == AMOS)
    lapsed = _to_day(owed, world, due + 1)
    assert (AMOS, "none", due) in lapsed.let_down and all(d[:2] != (AMOS, "let_go") for d in lapsed.let_down)
    try:
        after = engine.apply(lapsed, engine.LetItGo(AMOS), world)
    except engine.Refused:
        after = lapsed
    assert after.let_down == lapsed.let_down
    first = window(world, due, _rule(world), AMOS)[0]
    assert pool_state(replace(after, day=first), world, "amos") == "none"


def _hob_left(world: engine.World) -> str:
    return next(v for v in world.content.customers.visits if world.content.visit_by_id[v].villager == "hob"
                and ailment(world, v) is None) if world.content.customers is not None else ""


def test_one_pool_echo_a_day() -> None:
    world = _world()
    state = replace(_refused(world), let_down=((AMOS, "left", 1), (_hob_left(world), "left", 1)))
    assert pool_state(replace(state, day=4), world, "amos") == "left"
    assert pool_state(replace(state, day=4), world, "hob") == "left", "control: both are due on an empty day"
    full = replace(state, day=4, pool_echoes=(("echo_hob_left_1", 4),))
    assert pool_state(full, world, "amos") == QUIET


def test_one_echo_of_a_kind_per_villager_a_season() -> None:
    world = _world()
    state = replace(_refused(world), pool_echoes=(("echo_amos_left_1", 4),),
                    let_down=((AMOS, "left", 1), (AMOS, "left", 5), (AMOS, "let_go", 5)))
    assert window(world, 5, _rule(world), AMOS)[0] == 7
    assert pool_state(replace(state, day=7), world, "amos") == "let_go", "another kind still has room this season"
    second = replace(state, let_down=state.let_down[:2])
    assert pool_state(replace(second, day=7), world, "amos") == QUIET
    later = replace(second, let_down=((AMOS, "left", 1), (AMOS, "left", 13)))
    assert window(world, 13, _rule(world), AMOS)[0] >= 14
    assert pool_state(replace(later, day=window(world, 13, _rule(world), AMOS)[0]), world, "amos") == "left", "a new season"


def test_a_full_day_holds_an_echo_for_the_next_played_day_with_room_up_to_the_bound_then_drops_it() -> None:
    world = _world()
    rule = _rule(world)
    days = window(world, 1, rule, AMOS)
    assert len(days) == rule.hold + 1 and days[0] == 4
    state = replace(_refused(world), pool_echoes=(("echo_hob_left_1", 4),))
    assert pool_state(replace(state, day=4), world, "amos") == QUIET
    assert all(pool_state(replace(state, day=d), world, "amos") == "left" for d in days[1:])
    after = next(d.day for d in world.content.days.played if d.day > days[-1])
    assert pool_state(replace(state, day=after), world, "amos") == QUIET
    assert dropped(replace(state, day=days[-1]), replace(state, day=after), world) == ((AMOS, "left", len(days)),)
    shown = replace(state, pool_echoes=(*state.pool_echoes, ("echo_amos_left_1", days[1])))
    assert dropped(replace(shown, day=days[-1]), replace(shown, day=after), world) == ()
    assert pool_state(replace(shown, day=days[2]), world, "amos") == QUIET, "a shown echo is not due again"


def test_a_shown_echo_is_not_due_again_even_with_room_in_the_season() -> None:
    world = _world()
    pool = world.content.customers
    assert pool is not None and pool.echoes is not None
    roomy = replace(world, content=replace(world.content, customers=replace(pool, echoes=replace(pool.echoes, per_season=9))))
    days = window(roomy, 1, _rule(roomy), AMOS)
    state = replace(_refused(roomy), pool_echoes=(("echo_amos_left_1", days[0]),))
    assert pool_state(replace(state, day=days[1], pool_echoes=()), roomy, "amos") == "left", "control: due unshown"
    assert pool_state(replace(state, day=days[1]), roomy, "amos") == QUIET
