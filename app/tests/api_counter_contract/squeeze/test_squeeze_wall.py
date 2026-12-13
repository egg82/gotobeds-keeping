"""Each wall note names the other promise while the squeeze stands (`LedgerView.squeeze`; #965): playtest 6's days
36-37, Wilf's camphor ointment due day 38 and Ivy's due day 44, with the cart's one camphor lump on day 37."""
from dataclasses import replace

from gotobeds_app import engine
from gotobeds_app.api.views.wall.ledger import ledger_entry
from gotobeds_app.services import shipped

WORLD = shipped().world()
IVY, WILF, HOB, AMOS = "ivy_hands_chilblains", "wilf_hands_chilblains", "hob_hands_chapped", "amos_hands_chilblains"


def both(day: int = 36, wilf_aside: bool = False, **fields: object) -> engine.State:
    ledger = (engine.Open(WILF, 38, "camphor_ointment", "gave_comfrey", set_aside=wilf_aside),
              engine.Open(IVY, 44, "camphor_ointment", "gave_comfrey"))
    return replace(replace(engine.new_game(1, WORLD), day=day, slot=engine.Slot.MORNING, stock=(), ledger=ledger), **fields)


def too(state: engine.State, visit: str, due: int) -> tuple[str, str, str] | None:
    found = ledger_entry(state, WORLD, visit, due).squeeze
    return None if found is None else (found.ingredient.id, found.villager.id, "".join(s.text for s in found.line.spans))


def test_both_notes_name_the_other_promise_on_the_one_lump() -> None:
    assert too(both(), WILF, 38) == ("camphor", "ivy", "Ivy's needs it too")
    assert too(both(), IVY, 44) == ("camphor", "wilf", "Wilf's needs it too")


def test_two_others_are_both_named_in_ledger_order() -> None:
    hob = engine.Open(HOB, 40, "camphor_ointment", "gave_comfrey")
    assert too(both(ledger=(*both().ledger, hob)), IVY, 44) == ("camphor", "wilf", "Wilf's and Hob's need it too")


def test_three_others_name_the_first_and_count_the_rest() -> None:
    more = (engine.Open(HOB, 40, "camphor_ointment", "gave_comfrey"), engine.Open(AMOS, 41, "camphor_ointment", "gave_comfrey"))
    assert too(both(ledger=(*both().ledger, *more)), IVY, 44) == ("camphor", "wilf", "Wilf's and two others need it too")


def test_the_squeeze_stands_with_the_lump_bought_and_not_yet_made() -> None:
    bought = both(37, slot=engine.Slot.AFTERNOON, stock=(("camphor", 1),), bought=(("cart_camphor", 37),))
    assert too(bought, IVY, 44) == ("camphor", "wilf", "Wilf's needs it too")


def test_once_the_lump_is_made_for_wilf_the_squeeze_is_over() -> None:
    assert too(both(37, wilf_aside=True, slot=engine.Slot.AFTERNOON, bought=(("cart_camphor", 37),)), IVY, 44) is None
    assert ledger_entry(both(37, wilf_aside=True), WORLD, WILF, 38).squeeze is None, "a note with its remedy set aside lists no needs"
