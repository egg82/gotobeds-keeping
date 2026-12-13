"""The finish check takes the herb shelf's cap: a fog syrup due today, whose angelica and comfrey come only from the herb
bed, cannot be finished from a shelf already full with other plants, and can with room on it or with no cap."""
from dataclasses import replace

from gotobeds_app.engine import World
from gotobeds_app.engine.supply.finish import finish_refusal
from tests.guarantee_contract.test_slot_finish import FOG, FOG_DAY, morning_on, shut_world

FULL = {"valerian": 4, "sage": 2, "bog_myrtle": 2}


def _uncapped(w: World) -> World:
    sourcing = tuple(replace(s, cap=None) for s in w.content.sourcing)
    return replace(w, content=replace(w.content, sourcing=sourcing))


def test_a_full_shelf_leaves_no_room_for_the_syrups_plants() -> None:
    w = shut_world()
    assert finish_refusal(morning_on(FOG_DAY, w, **FULL), w, FOG_DAY, FOG) == "no_counter_time"


def test_room_on_the_shelf_lets_the_syrup_be_finished() -> None:
    w = shut_world()
    assert finish_refusal(morning_on(FOG_DAY, w, **{**FULL, "valerian": 2}), w, FOG_DAY, FOG) is None


def test_without_the_cap_the_full_shelf_would_pass() -> None:
    w = _uncapped(shut_world())
    assert finish_refusal(morning_on(FOG_DAY, w, **FULL), w, FOG_DAY, FOG) is None
