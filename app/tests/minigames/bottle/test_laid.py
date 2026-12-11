"""A case's `laid` layers: in the bottle when it opens, bottom first, never taken out. Fixture: a stable bottle begun with
the call and the chestnut laid, so only salt over the chestnut lets the road's ill luck alone come (the chestnut narrows
the call to the horse; with nothing laid the call goes straight in and salt is never needed)."""
import copy
from typing import Any

import pytest

from gotobeds_app.content.callings.cases import BottleCalling
from gotobeds_app.content.callings.table import bottle_table_of
from gotobeds_app.engine import Refused as EngineRefused
from gotobeds_app.minigames.bottle import (Add, CaseFormatError, Plan, Refused, Seal, add, added, case_from_data, check_case,
                                           check_guide, fewest_layers, reading, seal, start, take_out, walk, winners)
from tests.minigames.bottle.sample import item, subject

LAID: dict[str, Any] = {
    "id": "laid_stable",
    "items": [item("own_water", "call", calls=["road", "horse"]), item("chestnut", "narrow", calls=["horse"]),
              item("salt", "block"), item("pins", "turn_back"), item("honey", "gentle", ingredient="honey")],
    "subjects": [subject("road"), subject("horse", living=True)],
    "goal": {"comes": ["road"], "gentle": True},
    "layers": 5,
    "outcome": "laid_stable_made",
    "laid": ["own_water", "chestnut"],
}
SALT_PINS_HONEY = ("own_water", "chestnut", "salt", "pins", "honey")
SALT_HONEY_PINS = ("own_water", "chestnut", "salt", "honey", "pins")


def data() -> dict[str, Any]:
    return copy.deepcopy(LAID)


def without_laid() -> dict[str, Any]:
    d = data()
    del d["laid"]
    return d


def codes(d: dict[str, Any]) -> tuple[str, str]:
    with pytest.raises(CaseFormatError) as e:
        case_from_data(d)
    return e.value.where, e.value.reason


def test_the_solver_answers_only_with_salt_over_the_laid_layer() -> None:
    case = case_from_data(data())
    check = check_case(case)
    assert check.ok, check.failures
    assert sorted(winners(case)) == sorted([SALT_PINS_HONEY, SALT_HONEY_PINS])
    assert len(check.bottles) == 6 and abs(check.win_share - 2 / 6) < 1e-9
    assert all(b[:2] == ("own_water", "chestnut") for b in check.bottles)
    assert fewest_layers(case) == 3


def test_the_test_can_fail_salt_is_what_the_laid_layer_needs() -> None:
    free = case_from_data(without_laid())
    assert any("salt" not in w for w in winners(case_from_data({**without_laid(), "layers": 3})))
    assert free.laid == ()
    no_salt = data()
    no_salt["items"][2] = item("salt", "gentle")
    assert check_case(case_from_data(no_salt)).failures[0] == "no_winner"
    assert fewest_layers(case_from_data(no_salt)) is None


def test_it_opens_with_the_laid_layers_and_will_not_take_them_out() -> None:
    case = case_from_data(data())
    assert start(case) == Plan(("own_water", "chestnut"))
    with pytest.raises(Refused) as e:
        take_out(case, start(case))
    assert e.value.reason == "laid_layer"
    more = Plan(("own_water", "chestnut", "salt"))
    assert take_out(case, more) == start(case)
    with pytest.raises(Refused) as e:
        take_out(case_from_data(without_laid()), Plan(()))
    assert e.value.reason == "nothing_added"


def test_the_laid_layers_count_toward_the_ceiling() -> None:
    d = data()
    d["items"].append(item("thread", "narrow", calls=["horse"]))
    d["layers"] = 5
    case = case_from_data(d)
    full = Plan(SALT_PINS_HONEY)
    with pytest.raises(Refused) as e:
        add(case, full, "thread")
    assert e.value.reason == "bottle_full"
    assert len(check_case(case).bottles) == 4 * 3 * 2


def test_sealing_reads_the_whole_bottle_and_uses_only_what_was_added() -> None:
    case = case_from_data(data())
    out = seal(case, Plan(SALT_PINS_HONEY))
    assert (out.kind, out.outcome, out.uses) == ("called", "laid_stable_made", ("honey",))
    assert reading(case, Plan(SALT_PINS_HONEY)).status == "answered"
    assert seal(case, Plan(("own_water", "chestnut", "pins", "honey", "salt"))).kind == "uncalled"
    with pytest.raises(Refused) as e:
        seal(case, Plan(("salt", "pins", "honey")))
    assert e.value.reason == "laid_layer"


def test_a_calling_seals_with_its_laid_layers_in_the_plan() -> None:
    calling = BottleCalling(None, case_from_data(data()), "draft", True)
    assert calling.seal(SALT_PINS_HONEY).outcome == "laid_stable_made"
    with pytest.raises(EngineRefused):
        calling.seal(("salt", "pins", "honey"))


def test_a_laid_first_walks_only_the_added_layers() -> None:
    case = case_from_data(data())
    guide = walk(case)
    assert guide is not None
    assert [s.act for s in guide.steps] == [Add("salt"), Add("pins"), Add("honey"), Seal()]
    assert check_guide(case, guide) == ()
    assert added(case, Plan(SALT_PINS_HONEY)) == Plan(("salt", "pins", "honey"))
    flat = walk(case_from_data(without_laid()))
    assert flat is not None and len(flat.steps) == 6


def test_the_table_the_page_reads_carries_the_laid_layers() -> None:
    table = bottle_table_of(case_from_data(data()), True)
    assert table.laid == ("own_water", "chestnut") and table.layers == 5
    assert [s.item for s in table.steps] == ["salt", "pins", "honey", None]
    assert bottle_table_of(case_from_data(without_laid())).laid == ()


@pytest.mark.parametrize("field, value, where, reason", [
    ("laid", ["own_water", "ghost"], "laid[1]", "unknown_id"),
    ("laid", ["own_water", "own_water"], "laid", "duplicate_id"),
    ("laid", [], "laid", "too_few"),
    ("laid", "own_water", "laid", "bad_type"),
    ("layers", 2, "layers", "too_few"),
])
def test_a_laid_list_that_does_not_fit_the_case_is_refused(field: str, value: Any, where: str, reason: str) -> None:
    d = data()
    d[field] = value
    assert codes(d) == (where, reason)
