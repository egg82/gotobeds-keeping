"""The cart days a promise's wall note names (`api/views/wall/carts.py`): the next cart carrying an input the shop lacks, and
for a pool promise that lapses, the last one inside its window that carried it. Warm ginger needs ginger; the shipped
rotation brings it on days 16 (Tuesday), 23 (Tuesday) and 26 (Friday)."""
from dataclasses import replace

from gotobeds_app import engine
from gotobeds_app.api.line_views import LineView
from gotobeds_app.api.views.wall.carts import CartDayView
from gotobeds_app.api.views.wall.ledger import ledger_entry
from gotobeds_app.services import shipped

WORLD = shipped().world()
POOL, STORY = "ivy_stomach_chill", "bryony_gran_tired"
DUE = 24
"""Eight days (the pool's `promise_days`) on from day 16."""


def promise(day: int, visit: str = POOL, **fields: object) -> engine.State:
    state = replace(engine.new_game(1, WORLD), day=day, slot=engine.Slot.MORNING, stock=())
    return replace(state, ledger=(engine.Open(visit, DUE, "warm_ginger", "gave_ginger" if visit == POOL else "bryony_sleep_tea"),), **fields)


def text(line: LineView) -> str:
    return "".join(span.text for span in line.spans)


def cart(state: engine.State, field: str, visit: str = POOL, due: int = DUE, lapsing: bool = False) -> CartDayView | None:
    """The cart-day field `field` (`cart_next` or `cart_missed`) of the note for `visit` in `state`."""
    found: CartDayView | None = getattr(ledger_entry(state, WORLD, visit, due, lapsing), field)
    return found


def shown(found: CartDayView | None) -> tuple[str, int, str, str]:
    """What a present field says: the ingredient, the day, its weekday and the line (the date as the ledger names it)."""
    assert found is not None
    return found.ingredient.id, found.day.day, found.day.weekday, text(found.line)


def test_the_promise_names_the_next_cart_that_brings_what_it_lacks() -> None:
    assert WORLD.content.customers is not None and POOL in WORLD.content.customers.visits
    assert shown(cart(promise(17), "cart_next")) == ("ginger", 23, "tuesday", "Needs ginger · Josiah's cart, Tuesday 24 February")
    assert cart(promise(17), "cart_missed") is None


def test_a_cart_today_counts_until_the_night_and_none_before_the_due_day_names_nothing() -> None:
    assert shown(cart(promise(23), "cart_next"))[1] == 23
    assert cart(replace(promise(23), slot=engine.Slot.NIGHT), "cart_next") is None, "the next, day 26, falls after it is due"
    assert cart(promise(17), "cart_next", due=20) is None, "day 19's cart brings no ginger"


def test_a_promise_with_the_input_in_stock_names_no_cart() -> None:
    assert cart(replace(promise(17), stock=(("ginger", 1),)), "cart_next") is None


def test_a_lapsing_pool_promise_names_the_last_cart_that_carried_it_in_its_window() -> None:
    assert shown(cart(promise(25), "cart_missed", lapsing=True)) == ("ginger", 23, "tuesday", "Ginger was on Josiah's cart on Tuesday 24 February.")
    assert cart(promise(25), "cart_missed") is None, "only the lapse names it"
    assert cart(promise(25, STORY), "cart_missed", STORY, lapsing=True) is None, "only a pool promise does"
