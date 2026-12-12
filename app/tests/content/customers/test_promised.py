"""A pool customer who needs a remedy made up is promised it by `promise_days` and called back, never put on the ledger
by being let go (docs/decisions/trade.md, "A made remedy is promised, then called back for"). Seed 17's day-one customer is
Amos with a stiff ache, who is owed a mustard plaster."""
from dataclasses import replace
from functools import cache

from gotobeds_app import engine
from gotobeds_app.api.counter_views import counter_view
from gotobeds_app.content import check_content
from gotobeds_app.engine.content.kinds.customers import call_back_id
from gotobeds_app.services import shipped

AMOS = "amos_ache_stiff"
FIRST = (engine.Serve("bryony_gran_tired", "bryony_sleepless", "sleep_tea"), engine.Make("sleep_tea", "bryony_gran_tired"), engine.Next())
"""Day one's guided First done, so the morning's customer is at the counter."""


@cache
def _world() -> engine.World:
    return shipped().world()


def _at_amos(world: engine.World) -> engine.State:
    state = engine.new_game(17, world)
    for command in FIRST:
        state = engine.apply(state, command, world)
    assert engine.counter(state, world) == AMOS
    return state


def _serve(state: engine.State, world: engine.World) -> engine.State:
    return engine.apply(state, engine.Serve(AMOS, "stiffness", "mustard"), world)


def _on_ledger(state: engine.State) -> list[str]:
    return [o.visit for o in state.ledger]


def test_a_pool_customer_let_go_never_reaches_the_ledger_and_one_with_a_due_day_does() -> None:
    world = _world()
    assert AMOS not in _on_ledger(engine.apply(_at_amos(world), engine.Next(), world))
    due = tuple(replace(v, due_in_days=3) if v.id == AMOS else v for v in world.content.visits)
    planted = replace(world, content=replace(world.content, visits=due))
    assert AMOS in _on_ledger(engine.apply(_at_amos(planted), engine.Next(), planted)), "control: a due day puts a let-go visit on the ledger"


def test_a_serve_that_owes_falls_due_in_promise_days() -> None:
    world = _world()
    state = _at_amos(world)
    promise = world.content.customers.promise_days if world.content.customers is not None else None
    owed = next(o for o in _serve(state, world).ledger if o.visit == AMOS)
    assert promise is not None and owed.due == state.day + promise and owed.owes == "mustard_plaster"


def test_a_pool_promise_set_aside_is_called_back_and_the_ledger_empties() -> None:
    world = _world()
    served = _serve(_at_amos(world), world)
    stocked = replace(served, stock=(*served.stock, ("mustard_plaster", 1)))
    aside = engine.apply(stocked, engine.SetAside(AMOS), world)
    noon = engine.apply(aside, engine.EndSlot(), world)
    while engine.counter(noon, world) != call_back_id(AMOS):
        assert engine.counter(noon, world) is not None
        noon = engine.apply(noon, engine.Next(), world)
    assert AMOS in _on_ledger(noon)
    taken = engine.apply(noon, engine.Next(), world)
    assert AMOS not in _on_ledger(taken) and (call_back_id(AMOS), "seen") in taken.results


def test_the_counter_says_an_owing_pool_visit_must_be_made() -> None:
    world = _world()
    card = counter_view(_at_amos(world), world)
    assert card is not None
    assert [(f.remedy, f.kind) for f in card.remedy_from if f.remedy == "mustard"] == [("mustard", "made")]
    shelf = tuple(replace(v, on_outcome={k: replace(r, hands_over=None, promised=()) for k, r in v.on_outcome.items()}) if v.id == AMOS else v
                  for v in world.content.visits)
    planted = replace(world, content=replace(world.content, visits=shelf))
    card = counter_view(_at_amos(planted), planted)
    assert card is not None and {f.kind for f in card.remedy_from} == {"shelf"}, "control: with nothing handed over it is the shelf's"


def _not_plain(visits: tuple[engine.Visit, ...]) -> list[str]:
    lib = shipped()
    content = replace(lib.content, visits=visits)
    return [p.where for p in check_content(content, lib.calendar, lib.cases) if p.reason == "not_plain"]


def test_a_pool_visit_returns_only_by_the_call_back_scene_the_pool_gives_it() -> None:
    visits = shipped().content.visits
    owing = next(v for v in visits if v.id == AMOS)
    assert owing.returns == call_back_id(AMOS) and _not_plain(visits) == []
    authored = tuple(replace(v, returns="bryony_back_for_tea") if v.id == AMOS else v for v in visits)
    assert len(_not_plain(authored)) == 1
