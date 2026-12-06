"""Where a make's ingredients come from (#576): a stood-down make lists what the stock lacks and its sources, and an
owed note says the same. Each field keys on content fields, never on a name."""
from collections.abc import Callable
from dataclasses import replace
from functools import cache
from typing import Any

from gotobeds_app import engine
from gotobeds_app.api.stock_views import recipes_view
from gotobeds_app.api.views.sources import NeedView
from gotobeds_app.api.views.wall.ledger import ledger_view
from gotobeds_app.services import shipped

from .play import CASE

HERB_BED: dict[str, Any] = {"kind": "herb_bed", "name": None, "who": None, "slot": "afternoon", "weekdays": []}
BRYONY = {"id": "bryony", "name": "Bryony Teale", "portrait": "bryony"}
CARTER: dict[str, Any] = {"kind": "event", "name": "The carter", "who": None, "slot": "afternoon", "weekdays": ["tuesday", "friday"]}
VALERIAN = {"id": "valerian", "name": "Valerian", "icon": "valerian"}


@cache
def world() -> engine.World:
    return shipped().world()


def _until(state: engine.State, done: Callable[[engine.State], bool]) -> engine.State:
    for _ in range(40):
        if done(state):
            return state
        state = engine.apply(state, engine.Next() if engine.counter(state, world()) is not None else engine.EndSlot(), world())
    raise AssertionError("never reached")


def _owed_sleep_tea() -> engine.State:
    """Day one, Bryony served the sleep tea: owed it, with nothing set aside."""
    return engine.apply(engine.new_game(1, world()), engine.Serve(CASE, "bryony_sleepless", "sleep_tea"), world())


def _need(view: NeedView) -> tuple[str, int, list[dict[str, Any]]]:
    return view.ingredient.id, view.count, [s.model_dump() for s in view.sources]


def test_an_owed_note_lists_what_its_recipe_lacks_only_while_none_is_held_or_set_aside():
    owed = _owed_sleep_tea()
    entry = next(e for e in ledger_view(owed, world()) if e.visit == CASE)
    assert entry.owes is not None and entry.owes.id == "sleep_tea" and entry.needs == [], "the stock holds the valerian"
    short = replace(owed, stock=tuple((x, n) for x, n in owed.stock if x != "valerian"))
    entry = next(e for e in ledger_view(short, world()) if e.visit == CASE)
    assert [_need(n) for n in entry.needs] == [
        ("valerian", 1, [HERB_BED, {"kind": "trade", "name": None, "who": BRYONY, "slot": None, "weekdays": []}])]
    held = replace(short, stock=(*short.stock, ("sleep_tea", 1)))
    assert next(e for e in ledger_view(held, world()) if e.visit == CASE).needs == [], "one on the shelf can be set aside"


def test_a_make_the_stock_refuses_is_listed_stood_down_with_what_it_lacks_and_where_each_comes_from():
    afternoon = _until(engine.new_game(1, world()), lambda s: s.slot is engine.Slot.AFTERNOON)
    views = {r.id: r for r in recipes_view(afternoon, world())}
    bottle = views["chestnut_bottle"]
    assert bottle.refused == "not_in_stock"
    assert [_need(n) for n in bottle.missing] == [
        ("horse_chestnut", 1, [{"kind": "trade", "name": None, "who": {"id": "wat", "name": "Wat Fenner", "portrait": "wat"},
                                "slot": None, "weekdays": []}]),
        ("spirits", 1, [CARTER])]
    assert all(r.missing == [] for r in views.values() if r.refused is None)


def test_the_hours_code_comes_first_but_what_the_stock_lacks_is_still_listed():
    afternoon = _until(engine.new_game(1, world()), lambda s: s.slot is engine.Slot.AFTERNOON)
    sleep = next(r for r in world().content.recipes if r.id == "sleep_tea")
    bare = replace(afternoon, stock=tuple((x, n) for x, n in afternoon.stock if x != "valerian"))
    assert engine.stood_down(bare, world(), sleep) == "not_in_stock"
    tired = replace(bare, hours_left=1)
    view = next(r for r in recipes_view(tired, world()) if r.id == "sleep_tea")
    assert view.refused == "not_enough_hours" and [n.ingredient.model_dump() for n in view.missing] == [VALERIAN]


def test_no_make_is_stood_down_at_night():
    night = _until(engine.new_game(1, world()), lambda s: s.slot is engine.Slot.NIGHT)
    assert recipes_view(night, world()) == []
