"""The End sheet's cart line says where the cart's unit went when it went into another promise's make (`State.made_for`,
`LedgerView.cart_missed`; #965): playtest 6's day 44, Ivy's camphor ointment lapsing, the one camphor lump bought from
the cart on day 37 (Tuesday 10 March) and made into Wilf's ointment, set aside for him."""
from dataclasses import replace

from gotobeds_app import engine
from gotobeds_app.api.views.wall.ledger import ledger_entry
from gotobeds_app.engine.stored.upgrades import upgrade
from gotobeds_app.services import shipped

WORLD = shipped().world()
IVY, WILF, HOB = "ivy_hands_chilblains", "wilf_hands_chilblains", "hob_hands_chapped"
LUMP = (("cart_camphor", 37),)


def day44(made_for: tuple[tuple[str, str, int], ...], bought: tuple[tuple[str, int], ...] = LUMP) -> str | None:
    ledger = (engine.Open(IVY, 44, "camphor_ointment", "gave_comfrey"),)
    state = replace(engine.new_game(1, WORLD), day=44, slot=engine.Slot.NIGHT, stock=(), ledger=ledger, bought=bought, made_for=made_for)
    missed = ledger_entry(state, WORLD, IVY, 44, lapsing=True).cart_missed
    return None if missed is None else "".join(s.text for s in missed.line.spans)


def test_the_lump_made_for_wilf_is_named() -> None:
    assert day44(((WILF, "camphor_ointment", 37),)) == (
        "Josiah's cart had camphor on Tuesday 10 March, and the camphor went into Wilf's ointment.")


def test_otherwise_the_line_is_unchanged() -> None:
    plain = "Josiah's cart had camphor on Tuesday 10 March."
    assert day44(()) == plain, "made for nobody, or a save from before made_for"
    assert day44(((WILF, "camphor_ointment", 37),), bought=()) == plain, "the lump was never bought"
    assert day44(((WILF, "camphor_ointment", 36),)) == plain, "a make before the cart came took another unit"
    assert day44(((IVY, "camphor_ointment", 38),)) == plain, "her own make is not another promise's"


def test_the_first_later_make_for_another_is_named() -> None:
    assert day44(((HOB, "camphor_ointment", 39), (WILF, "camphor_ointment", 40))) == (
        "Josiah's cart had camphor on Tuesday 10 March, and the camphor went into Hob's ointment.")


def test_a_make_set_aside_records_its_promise_recipe_and_day() -> None:
    ledger = (engine.Open(WILF, 38, "camphor_ointment", "gave_comfrey"), engine.Open(IVY, 44, "camphor_ointment", "gave_comfrey"))
    state = replace(engine.new_game(1, WORLD), day=37, slot=engine.Slot.AFTERNOON, stock=(("camphor", 1),), ledger=ledger, bought=LUMP)
    after = engine.make(state, WORLD, engine.Make("camphor_ointment", aside=WILF))
    assert after.made_for == ((WILF, "camphor_ointment", 37),)
    assert engine.make(state, WORLD, engine.Make("camphor_ointment")).made_for == (), "a make for the shelf records none"


def test_a_save_from_format_8_holds_no_makes() -> None:
    wired = engine.state_to_wire(engine.new_game(1, WORLD))
    old = {k: v for k, v in wired.items() if k != "made_for"}
    assert engine.state_from_wire(upgrade(8, old)).made_for == ()


def test_a_remedy_without_a_noun_goes_by_its_name_and_the_good_is_named_again() -> None:
    josiah, hob = "josiah_tooth_hollow_harvest", "hob_tooth_hollow"
    ledger = (engine.Open(josiah, 45, "oil_of_cloves", "gave_cloves"),)
    state = replace(engine.new_game(1, WORLD), day=45, slot=engine.Slot.NIGHT, stock=(), ledger=ledger,
                    bought=(("cart_cloves", 40),), made_for=((hob, "oil_of_cloves", 41),))
    missed = ledger_entry(state, WORLD, josiah, 45, lapsing=True).cart_missed
    assert missed is not None
    assert "".join(s.text for s in missed.line.spans) == "Josiah's cart had cloves on Friday 13 March, and the cloves went into Hob's oil of cloves."
