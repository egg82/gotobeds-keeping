"""A forgetting spends one of each herb-bed plant bound into its bundle (#991; `back_room/forgetting.py`): the whole
bundle, whatever the plan burns. Short of one, `Burn` is refused `not_in_stock` and nothing is paid, and the listing
greys it with that reason before the bundle is lit."""
from dataclasses import replace

from gotobeds_app.content.forgettings import HearthForgetting
from gotobeds_app.engine import Burn, State, World, apply, forget_work
from gotobeds_app.minigames.forget.model import HerbsFrom
from tests.back_room_contract.test_forgetting import GUIDED, owed, world
from tests.minigames.forget.sample import bundle, first
from tests.visits_contract.build import refusal


def _bound_world(herbs_from: HerbsFrom = "shop") -> World:
    case = first()
    herbs = tuple(replace(h, ingredient="leaf") if h.id == "son" else h for h in case.herbs)
    w = world()
    bound = HearthForgetting(replace(case, herbs=herbs, herbs_from=herbs_from))
    return replace(w, forgettings={"first": bound, "bundle": HearthForgetting(bundle())})


def _holding(state: State, leaf: int) -> State:
    return replace(state, stock=tuple((x, n) for x, n in ((*((k, v) for k, v in state.stock if k != "leaf"), ("leaf", leaf))) if n))


def test_burning_spends_one_of_each_bed_plant_bound_in_the_bundle_even_one_spared() -> None:
    w = _bound_world()
    night = _holding(owed(w), 2)
    after = apply(night, Burn("v_pat", *GUIDED), w)
    assert dict(after.stock).get("leaf") == 1, "the spared boy's myrtle is bound in, so it is spent"


def test_a_forgetting_short_of_a_bed_plant_is_refused_and_greyed_and_pays_nothing() -> None:
    w = _bound_world()
    night = _holding(owed(w), 0)
    assert refusal(night, Burn("v_pat", *GUIDED), w) == "not_in_stock"
    [work] = forget_work(night, w)
    assert work.refused == "not_in_stock"
    assert [x.refused for x in forget_work(_holding(owed(w), 1), w)] == [None], "the control: one held, nothing greyed"


def test_a_bundle_the_asker_brings_spends_no_bed_plant_and_is_not_refused_short() -> None:
    brought = _bound_world("asker")
    night = _holding(owed(brought), 0)
    assert [x.refused for x in forget_work(night, brought)] == [None]
    assert dict(apply(night, Burn("v_pat", *GUIDED), brought).stock).get("leaf") is None


def test_a_bundle_with_no_bed_plants_spends_nothing() -> None:
    w = world()
    night = _holding(owed(w), 2)
    assert dict(apply(night, Burn("v_pat", *GUIDED), w).stock).get("leaf") == 2
