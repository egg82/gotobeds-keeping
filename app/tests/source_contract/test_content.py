"""The sourcing content format and its load-time checks (`engine/content/__init__.py`; `content/__init__.py`, check 8)."""
from typing import Any

import pytest

from gotobeds_app.content import check_content
from gotobeds_app.engine import ContentFormatError, Supply, content_from_data

from tests.source_contract import build as sb
from tests.visits_contract import build as vb


def _parse(**changes: Any) -> None:
    data = sb.content_data(sourcing=[{**sb.SOURCING[1], **changes}])
    content_from_data(data)


def _fault(**changes: Any) -> tuple[str, str]:
    with pytest.raises(ContentFormatError) as caught:
        _parse(**changes)
    return caught.value.where, caught.value.reason


def test_a_sourcing_parses_to_its_fields() -> None:
    content = content_from_data(sb.content_data())
    cart = content.sourcing[1]
    assert (cart.id, cart.name, cart.supply, cart.hours) == ("cart", "Order from the cart", Supply("event", "tue"), 1)
    assert cart.brings == (("salt", 2),) and cart.wants == ("bottle", "tea")
    assert content.sourcing[0].wants == ()


def test_sourcing_is_an_optional_kind() -> None:
    data = sb.content_data()
    del data["sourcing"]
    assert content_from_data(data).sourcing == ()


def test_format_faults() -> None:
    assert _fault(hours=0) == ("sourcing[0].hours", "bad_value")
    assert _fault(brings={}) == ("sourcing[0].brings", "bad_value")
    assert _fault(wants=[]) == ("sourcing[0].wants", "bad_value")
    assert _fault(**{"from": {"kind": "trade", "villager": "wilf"}}) == ("sourcing[0].from.kind", "bad_value")
    assert _fault(arrives_in_days=-1) == ("sourcing[0].arrives_in_days", "bad_value")
    assert _fault(colour="red") == ("sourcing[0].colour", "unknown_field")


def test_a_repeated_id_is_refused() -> None:
    with pytest.raises(ContentFormatError) as caught:
        content_from_data(sb.content_data(sourcing=[sb.SOURCING[0], sb.SOURCING[0]]))
    assert (caught.value.where, caught.value.reason) == ("sourcing[1].id", "duplicate_id")


def _problems(sourcing: list[dict[str, Any]]) -> list[tuple[str, str]]:
    content = content_from_data(sb.content_data(sourcing=sourcing))
    found = check_content(content, vb.calendar(), {})  # no cases: only the sourcing and ingredient problems are read
    return [(p.where, p.reason) for p in found if p.where.startswith(("sourcing", "ingredients"))]


def test_the_shipped_shape_is_sound() -> None:
    assert _problems(sb.SOURCING) == []


def test_unknown_references() -> None:
    bad = {**sb.SOURCING[1], "from": {"kind": "event", "event": "nope"}, "brings": {"salt": 1, "ghost": 1}, "wants": ["bottle", "x"]}
    found = _problems([sb.SOURCING[0], bad])
    assert ("sourcing[1].from", "unknown_id") in found
    assert ("sourcing[1].brings.ghost", "unknown_id") in found
    assert ("sourcing[1].wants[1]", "unknown_id") in found


def test_a_sourcing_brings_only_what_its_supply_brings() -> None:
    wrong = {**sb.SOURCING[0], "brings": {"root": 1, "salt": 1}}
    assert ("sourcing[0].brings.salt", "not_supplied_by") in _problems([wrong, sb.SOURCING[1]])


def test_every_stocked_supply_is_brought_by_some_sourcing() -> None:
    no_fern = {**sb.SOURCING[0], "brings": {"root": 1}}
    assert _problems([no_fern, sb.SOURCING[1]]) == [("ingredients[2].from[0]", "no_sourcing")]
    assert ("ingredients[1].from[0]", "no_sourcing") in _problems([sb.SOURCING[0]])


def test_content_with_no_sourcing_is_not_held_to_it() -> None:
    assert _problems([]) == []


def test_a_sourcing_may_want_an_ingredient_the_shop_keeps() -> None:
    """A price may be something the shop has on hand, such as a root from the bed, beside a counter remedy (#777)."""
    rooted = {**sb.SOURCING[1], "wants": ["tea", "root"]}
    assert _problems([sb.SOURCING[0], rooted]) == []
