"""The shop's endings are told apart by whether any linctus was made, and the load check on a visit's wanted remedy
(`content/supply_checks.py`) fires on an input no lot brings in time."""
from dataclasses import replace

from gotobeds_app.engine import WEEK_DAYS, Slot, holds, new_game, unsourced
from gotobeds_app.services import shipped

LIB = shipped()
WORLD = LIB.world()
CONTENT = LIB.content
LINCTUS = next(r for r in CONTENT.recipes if r.id == "linctus")
PAIRS = (("shop_last_morning", "shop_last_morning_unmade"), ("shop_new_label", "shop_new_label_unmade"))
"""Each ending scene with linctus made, and its sibling with none."""


def _on(day: int, slot: Slot, stock: tuple[tuple[str, int], ...] = ()):
    return replace(new_game(1, WORLD), day=day, slot=slot, stock=stock)


def test_each_ending_with_linctus_made_and_its_sibling_with_none_are_exclusive_on_made() -> None:
    scenes = CONTENT.scene_by_id
    made, unmade = _on(284, Slot.MORNING), _on(284, Slot.MORNING)
    made = replace(made, made=(("linctus", 1),))
    for with_it, without in PAIRS:
        a, b = scenes[with_it].when, scenes[without].when
        assert a is not None and b is not None
        rest_a = [c for c in a.conditions if c.made is None]
        rest_b = [c for c in b.conditions if c.made is None]
        assert rest_a == rest_b and len(rest_a) == len(a.conditions) - 1, with_it
        [ma] = [c for c in a.conditions if c.made == "linctus"]
        [mb] = [c for c in b.conditions if c.made == "linctus"]
        assert (holds(made, WORLD, ma), holds(made, WORLD, mb)) == (True, False), with_it
        assert (holds(unmade, WORLD, ma), holds(unmade, WORLD, mb)) == (False, True), with_it


def test_nans_want_is_sourced_in_time_and_the_load_check_would_fire_on_an_input_no_lot_brings_that_week() -> None:
    """The load-time check (`content/supply_checks.py`, `scenes[i].wants`) asks `unsourced` over the week from the scene's
    day: honey, brought by no sourcing, is skipped, and sage comes from the herb bed. A lot-only input fails it."""
    want = CONTENT.scene_by_id["nan_in_for_linctus"].wants
    assert want is not None and want.recipe == "linctus"
    assert unsourced(WORLD, LINCTUS.inputs, 9, 9 + WEEK_DAYS - 1) == ()
    assert unsourced(WORLD, (("honey", 1), ("camphor", 1)), 9, 9 + WEEK_DAYS - 1) == ("camphor",)
