"""The case's foot names the squeeze before the commit (`RemedyFromView.squeeze`; #965): playtest 6's day 36, Ivy's
chilblains offered while Wilf's camphor ointment, due day 38, is still owed, and the one camphor lump of the cart's
rotation in her window comes on day 37 (Tuesday 10 March). Her promise falls due on day 44, Tuesday 17 March."""
from dataclasses import replace

from gotobeds_app import engine
from gotobeds_app.api.line_views import LineView
from gotobeds_app.api.views.wall.remedy_from import remedy_from
from gotobeds_app.api.views.wall.squeeze import foot_line
from gotobeds_app.engine.supply.squeeze import Squeeze
from gotobeds_app.services import shipped

WORLD = shipped().world()
IVY, WILF, HOB = "ivy_hands_chilblains", "wilf_hands_chilblains", "hob_hands_chapped"
OINTMENT = "camphor_ointment"


def owed(visit: str, due: int, set_aside: bool = False) -> engine.Open:
    return engine.Open(visit, due, OINTMENT, "gave_comfrey", set_aside=set_aside)


def day36(*ledger: engine.Open, **fields: object) -> engine.State:
    state = replace(engine.new_game(1, WORLD), day=36, slot=engine.Slot.MORNING, stock=(), ledger=ledger)
    return replace(state, **fields)


def text(line: LineView | None) -> str | None:
    return None if line is None else "".join(span.text for span in line.spans)


def foot(state: engine.State) -> str | None:
    made = next(f for f in remedy_from(state, WORLD, WORLD.content.visit_by_id[IVY]) if f.remedy == "comfrey")
    assert made.kind == "made"
    return text(made.squeeze)


def test_the_cart_rotation_brings_one_lump_in_her_window() -> None:
    assert engine.cart_days(WORLD, "camphor", 36, 46) == (37,)
    recipe = engine.recipe_for(WORLD, OINTMENT)
    assert recipe is not None and recipe.inputs == (("camphor", 1),)


def test_another_promise_waiting_on_the_one_lump_is_named_with_the_later_due_day() -> None:
    assert foot(day36(owed(WILF, 38))) == "Wilf is waiting on camphor too, and only one comes before Tuesday 17 March."


def test_a_rival_due_later_names_its_own_day() -> None:
    assert foot(day36(owed(WILF, 46))) == "Wilf is waiting on camphor too, and only one comes before Thursday 19 March."


def test_several_rivals_name_the_first_in_ledger_order() -> None:
    hob = engine.Open(HOB, 40, OINTMENT, "gave_comfrey")
    assert foot(day36(owed(WILF, 38), hob)) == "Wilf and others are waiting on camphor too, and only one comes before Tuesday 17 March."
    assert foot(day36(owed(WILF, 38), hob, stock=(("camphor", 1),))) == (
        "Wilf and others are waiting on camphor too, and only two come before Tuesday 17 March.")


def test_each_form_has_its_line() -> None:
    """Shipped recipes take one unit each, so one rival with two coming is not reachable from a state yet."""
    lots = WORLD.content.lots
    assert lots is not None
    forms = {(rivals, units): foot_line(lots, Squeeze("camphor", (WILF, HOB)[:rivals], units, 44)) for rivals in (1, 2) for units in (1, 2)}
    assert forms == {(1, 1): "cart_squeeze", (1, 2): "cart_squeeze_many", (2, 1): "cart_squeeze_others", (2, 2): "cart_squeeze_others_many"}
    many = next(line for line in WORLD.content.lines if line.id == "cart_squeeze_many")
    assert "".join(span.text for span in many.spans) == "Wilf is waiting on camphor too, and only two come before Tuesday 17 March."


def test_no_squeeze_says_nothing() -> None:
    assert foot(day36()) is None, "no other promise"
    assert foot(day36(owed(WILF, 38, set_aside=True))) is None, "Wilf's is set aside"
    assert foot(day36(owed(WILF, 38), stock=(("camphor_ointment", 1),))) is None, "a jar on the shelf covers Wilf"
    assert foot(day36(owed(WILF, 38), stock=(("camphor", 1),))) is None, "one held and one coming cover both"
    assert foot(day36(owed(WILF, 38), slot=engine.Slot.NIGHT, day=37)) is None, "nothing comes: nothing to share"


def test_a_lot_bought_today_counts_once() -> None:
    bought = day36(owed(WILF, 38), day=37, slot=engine.Slot.AFTERNOON, stock=(("camphor", 1),), bought=(("cart_camphor", 37),))
    assert foot(bought) == "Wilf is waiting on camphor too, and only one comes before Wednesday 18 March.", "her due day is 45 now"
