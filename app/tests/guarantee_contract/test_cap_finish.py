"""The finish check takes the herb bed's per-plant cap: a fog syrup due today, whose angelica and comfrey come only from
the herb bed, can be finished from a shelf full of other plants, and cannot when its recipe asks more comfrey than the
cap lets the shelf hold; the control drops the cap."""
from dataclasses import replace

from gotobeds_app.engine import World
from gotobeds_app.engine.supply.finish import finish_refusal
from tests.guarantee_contract.test_slot_finish import FOG, FOG_DAY, morning_on, shut_world

FULL = {"valerian": 3, "sage": 3, "bog_myrtle": 3}


def _capped(w: World, cap: int | None) -> World:
    sourcing = tuple(replace(s, cap=cap) for s in w.content.sourcing)
    return replace(w, content=replace(w.content, sourcing=sourcing))


def _two_comfrey(w: World) -> World:
    recipes = tuple(replace(r, inputs=(("angelica", 1), ("comfrey", 2))) if r.id == FOG else r for r in w.content.recipes)
    return replace(w, content=replace(w.content, recipes=recipes))


def test_a_shelf_full_of_other_plants_leaves_room_for_the_syrups_plants() -> None:
    w = shut_world()
    assert finish_refusal(morning_on(FOG_DAY, w, **FULL), w, FOG_DAY, FOG) is None


def test_a_recipe_asking_more_of_a_plant_than_the_cap_cannot_be_finished() -> None:
    w = _capped(_two_comfrey(shut_world()), 1)
    assert finish_refusal(morning_on(FOG_DAY, w, comfrey=1), w, FOG_DAY, FOG) == "no_counter_time"


def test_without_the_cap_the_same_recipe_would_pass() -> None:
    w = _capped(_two_comfrey(shut_world()), None)
    assert finish_refusal(morning_on(FOG_DAY, w, comfrey=1), w, FOG_DAY, FOG) is None
