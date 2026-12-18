"""Where a make's or a remedy's ingredients come from (#576, #580): a stood-down make lists what the stock lacks and its
sources, an owed note says the same, and a diagnosis visit says before the serve whether its remedy is a jar from
Ebba's shelf or must be made, and from what. Each field keys on content fields, never on a name."""
from collections.abc import Callable
from dataclasses import replace
from functools import cache
from typing import Any

from gotobeds_app import engine
from gotobeds_app.api.counter_views import CounterView, counter_view
from gotobeds_app.api.stock_views import recipes_view
from gotobeds_app.api.views.sources import NeedView
from gotobeds_app.api.views.wall.ledger import ledger_view
from gotobeds_app.services import shipped

from .play import CASE
from tests.guided import past_guided, unheld

HERB_BED: dict[str, Any] = {"kind": "herb_bed", "name": None, "who": None, "slot": "afternoon", "weekdays": [],
                            "tended_this_week": False}
BRYONY = {"id": "bryony", "name": "Bryony Teale", "called": "Bryony", "portrait": "bryony"}
CARTER: dict[str, Any] = {"kind": "event", "name": "The carter", "who": None, "slot": "afternoon", "weekdays": ["tuesday", "friday"],
                          "tended_this_week": None}
VALERIAN = {"id": "valerian", "name": "Valerian", "icon": "valerian"}


@cache
def world() -> engine.World:
    return shipped().world()


def _until(state: engine.State, done: Callable[[engine.State], bool]) -> engine.State:
    for _ in range(40):
        if done(state):
            return state
        state = engine.apply(state, unheld(state, world(), engine.Next() if engine.counter(state, world()) is not None else engine.EndSlot()), world())
    raise AssertionError("never reached")


def _owed_sleep_tea() -> engine.State:
    """Day one, Bryony served the sleep tea: owed it, with nothing set aside."""
    return engine.apply(engine.new_game(1, world()), engine.Serve(CASE, "bryony_sleepless", "sleep_tea"), world())


def _need(view: NeedView) -> tuple[str, int, int, list[dict[str, Any]]]:
    return view.ingredient.id, view.count, view.short, [s.model_dump() for s in view.sources]


BRYONY_TRADES: dict[str, Any] = {"kind": "trade", "name": None, "who": BRYONY, "slot": None, "weekdays": [],
                                 "tended_this_week": None}


def _from(card: CounterView | None) -> list[tuple[str, str, list[tuple[str, int, int, list[dict[str, Any]]]]]]:
    assert card is not None
    return [(f.remedy, f.kind, [_need(n) for n in f.needs]) for f in card.remedy_from]


def test_only_bryonys_sleep_tea_is_marked_made_and_it_says_what_it_uses_or_lacks():
    new = engine.new_game(1, world())
    card = counter_view(new, world())
    assert card is not None and (card.beat, card.serve_hours) == (CASE, 0)
    assert _from(card) == [("sleep_tea", "made", [("valerian", 1, 0, [HERB_BED, BRYONY_TRADES])])], \
        "keyed by the remedy picked: the tonic and the cordial hand nothing over, so they say nothing"
    bare = replace(new, stock=tuple((x, n) for x, n in new.stock if x != "valerian"))
    assert _from(counter_view(bare, world())) == [("sleep_tea", "made", [("valerian", 1, 1, [HERB_BED, BRYONY_TRADES])])]


def test_a_visit_whose_replies_hand_nothing_over_says_nothing_of_where_it_comes_from():
    visits = tuple(v if v.id != CASE else replace(v, on_outcome={k: replace(r, hands_over=None, promised=())
                                                                for k, r in v.on_outcome.items()}) for v in world().content.visits)
    planted = replace(world(), content=replace(world().content, visits=visits))
    card = counter_view(engine.new_game(1, planted), planted)
    assert card is not None and card.remedy_from == []


def test_every_remedy_of_an_ordinary_customer_is_from_the_shelf_and_a_scene_has_none():
    state = _until(past_guided(engine.new_game(1, world()), world()),
                   lambda s: engine.is_customer(world(), engine.counter(s, world()) or ""))
    card = counter_view(state, world())
    assert card is not None and card.case is not None and card.serve_hours == engine.SERVE_HOURS
    assert _from(card) == [(r, "shelf", []) for r in world().cases[card.case].outcomes()]
    assert len(card.remedy_from) == 3
    scene = counter_view(past_guided(engine.new_game(1, world()), world()), world())
    assert scene is not None and (scene.kind, scene.remedy_from) == ("scene", [])


def test_an_owed_note_lists_its_recipe_with_what_it_lacks_only_while_none_is_held_or_set_aside():
    owed = _owed_sleep_tea()
    entry = next(e for e in ledger_view(owed, world()) if e.visit == CASE)
    assert entry.owes is not None and entry.owes.id == "sleep_tea"
    assert [_need(n) for n in entry.needs] == [("valerian", 1, 0, [HERB_BED, BRYONY_TRADES])], "the stock holds the valerian"
    short = replace(owed, stock=tuple((x, n) for x, n in owed.stock if x != "valerian"))
    entry = next(e for e in ledger_view(short, world()) if e.visit == CASE)
    assert [_need(n) for n in entry.needs] == [("valerian", 1, 1, [HERB_BED, BRYONY_TRADES])]
    held = replace(short, stock=(*short.stock, ("sleep_tea", 1)))
    assert next(e for e in ledger_view(held, world()) if e.visit == CASE).needs == [], "one on the shelf can be set aside"


def test_a_make_the_stock_refuses_is_listed_stood_down_with_what_it_lacks_and_where_each_comes_from():
    afternoon = _until(engine.new_game(1, world()), lambda s: s.slot is engine.Slot.AFTERNOON)
    views = {r.id: r for r in recipes_view(afternoon, world())}
    bottle = views["chestnut_bottle"]
    assert bottle.refused == "not_in_stock"
    assert [_need(n) for n in bottle.missing] == [
        ("horse_chestnut", 1, 1, [{"kind": "trade", "name": None, "who": {"id": "wat", "name": "Wat Fenner", "called": "Wat", "portrait": "wat"},
                                "slot": None, "weekdays": [], "tended_this_week": None}]),
        ("spirits", 1, 1, [CARTER])]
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
