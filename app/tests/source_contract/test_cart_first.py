"""A recipe has at most one input the cart brings first (`check_lots`, `two_cart_first`; #965): a promise's wall note and the
mortar card carry one cart line (`LedgerView.cart_next`), the soonest, so a second cart-first good would go unsaid."""
from dataclasses import replace

from gotobeds_app.content import check_content
from gotobeds_app.engine import Content
from gotobeds_app.services import shipped

SHIPPED = shipped()


def problems(content: Content) -> list[tuple[str, str, tuple[str, ...]]]:
    return [(p.where, p.reason, p.detail) for p in check_content(content, SHIPPED.calendar, SHIPPED.cases) if p.reason == "two_cart_first"]


def test_the_shipped_recipes_hold_at_most_one_cart_first_good() -> None:
    assert problems(SHIPPED.content) == []


def test_a_recipe_with_two_cart_first_goods_is_named() -> None:
    content = SHIPPED.content
    assert content.lots is not None
    carted = [i.id for i in content.ingredients if i.supplies and i.supplies[0].kind == "event" and i.supplies[0].ref == content.lots.event]
    planted = replace(content.recipes[0], id="planted_two", inputs=((carted[0], 1), (carted[1], 1)))
    found = problems(replace(content, recipes=(*content.recipes, planted)))
    assert found == [(f"recipes[{len(content.recipes)}]", "two_cart_first", ("planted_two",))]
