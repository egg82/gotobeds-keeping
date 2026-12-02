"""A `when` on `heavier` (`engine/endings/colour.py`, `heavier`; `content/endings/checks.py`): `{"heavier": [cost, cost],
"is": [...]}` holds by which of the two costs was paid more often, a tie going to the first, and only a `when` that also names
an ending may use it, since the costs move until the ending is fixed."""
from dataclasses import replace

import pytest

from gotobeds_app.content.endings.checks import check_endings
from gotobeds_app.engine import Scene, When, calendar_from_data, heavier, scene_from_data
from gotobeds_app.engine.passing.beat_state import holds
from tests.ending_contract.build import DAY, calendar_data, on, world
from tests.ending_contract.test_content import placed_on


@pytest.mark.parametrize(("years", "slept", "wanted"), [(3, 2, "years"), (2, 3, "sleep"), (2, 2, "years"), (0, 0, "years")])
def test_the_heavier_of_years_and_sleep_is_the_one_paid_more_often_ties_to_years(years: int, slept: int, wanted: str):
    state = on(workings=("keeping",) * years, slept=slept)
    assert heavier(state, ("years", "sleep")) == wanted
    assert holds(state, world(), When(None, (wanted,), heavier=("years", "sleep")))


def test_a_when_on_heavier_parses_beside_an_ending():
    when = scene_from_data({"id": "s", "cast": [], "lines": [], "source": "draft",
                            "when": [{"ending": "shop", "is": ["few"]}, {"heavier": ["years", "sleep"], "is": ["sleep"]}]}).when
    assert when is not None and when.also == (When(None, ("sleep",), heavier=("years", "sleep")),)


def problems(*conditions: When) -> list[tuple[str, str]]:
    first, *rest = conditions
    scene = Scene("x", (), (), "draft", when=replace(first, also=tuple(rest)))
    content = world().content
    checked = replace(content, days=placed_on(DAY), scenes=(*content.scenes, scene))
    return [(p.where, p.reason) for p in check_endings(checked, calendar_from_data(calendar_data())) if p.where.startswith("scenes[1]")]


def test_the_checks_name_an_unended_heavier():
    ended = When(None, ("few",), ending="shop")
    assert problems(ended, When(None, ("years",), heavier=("years", "sleep"))) == []
    assert problems(When(None, ("years",), heavier=("years", "sleep"))) == [("scenes[1].when", "heavier_unended")]


@pytest.mark.parametrize(("costs", "reason"), [(("years",), "bad_value"), (("years", "sleep", "memories"), "bad_value"),
                                               (("years", "nope"), "unknown_id"), (("sleep", "sleep"), "duplicate_id")])
def test_the_checks_refuse_a_pair_that_is_not_two_distinct_costs(costs: tuple[str, ...], reason: str):
    ended = When(None, ("few",), ending="shop")
    assert problems(ended, When(None, ("years",), heavier=costs)) == [("scenes[1].when[1].heavier", reason)]


def test_the_checks_refuse_a_state_that_is_not_one_of_the_pair():
    ended = When(None, ("few",), ending="shop")
    assert problems(ended, When(None, ("memories",), heavier=("years", "sleep"))) == [("scenes[1].when[1].is[0]", "unknown_state")]


def test_any_two_costs_compare_with_the_same_payments_and_tie_order():
    state = on(workings=("keeping", "keeping", "forgetting", "forgetting", "forgetting"), slept=2)
    assert heavier(state, ("years", "memories")) == "memories"
    assert heavier(state, ("memories", "sleep")) == "memories"
    assert heavier(state, ("sleep", "years")) == "sleep"
    assert holds(state, world(), When(None, ("memories",), heavier=("sleep", "memories")))
