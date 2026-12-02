"""A `when` on `heavier` (`engine/endings/colour.py`, `heavier`; `content/endings/checks.py`): `{"heavier": pair, "is":
[...]}` holds by which cost of the pair was paid more often, a tie going to the first, and only a `when` that also names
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
    assert heavier(state, "years_sleep") == wanted
    assert holds(state, world(), When(None, (wanted,), heavier="years_sleep"))


def test_a_when_on_heavier_parses_beside_an_ending():
    when = scene_from_data({"id": "s", "cast": [], "lines": [], "source": "draft",
                            "when": [{"ending": "shop", "is": ["few"]}, {"heavier": "years_sleep", "is": ["sleep"]}]}).when
    assert when is not None and when.also == (When(None, ("sleep",), heavier="years_sleep"),)


def test_the_checks_name_an_unended_heavier_an_unknown_pair_and_an_unknown_cost():
    content, calendar = world().content, calendar_from_data(calendar_data())
    def problems(*conditions: When) -> list[tuple[str, str]]:
        first, *rest = conditions
        scene = Scene("x", (), (), "draft", when=replace(first, also=tuple(rest)))
        checked = replace(content, days=placed_on(DAY), scenes=(*content.scenes, scene))
        return [(p.where, p.reason) for p in check_endings(checked, calendar) if p.where.startswith("scenes[1]")]
    ended = When(None, ("few",), ending="shop")
    assert problems(ended, When(None, ("years",), heavier="years_sleep")) == []
    assert problems(When(None, ("years",), heavier="years_sleep")) == [("scenes[1].when", "heavier_unended")]
    assert problems(ended, When(None, ("years",), heavier="nope")) == [("scenes[1].when[1].heavier", "unknown_id")]
    assert problems(ended, When(None, ("memories",), heavier="years_sleep")) == [("scenes[1].when[1].is[0]", "unknown_state")]
