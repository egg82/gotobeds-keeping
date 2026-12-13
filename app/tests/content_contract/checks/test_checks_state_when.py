"""A `when` on this day's (or any) slept morning, a recipe made, a shelf's clue or the years spent (`content/returns/`): a scene may wait on it, a visit may
not, and the keys and states must be known."""
import pytest

from gotobeds_app.content import check_whens
from tests.content_contract.build import Data, content, data, put
from tests.content_contract.test_recipes import with_recipe


def listing(d: Data) -> list[tuple[str, str]]:
    return [(p.where, p.reason) for p in check_whens(content(d), {})]

SCENE = ("scenes", 0, "when")
VISIT = ("visits", 1, "when")
SLEPT = {"slept": "today", "is": ["slept", "awake"]}
MADE = {"made": "any", "is": ["made", "unmade"]}


def test_a_scene_may_wait_on_a_morning_slept_through() -> None:
    assert content(put(data(), SCENE, SLEPT)).scenes[0].when is not None
    assert listing(put(data(), SCENE, SLEPT)) == []


def test_a_scene_may_wait_on_any_morning_slept_through_or_on_a_recipe_made() -> None:
    assert listing(put(data(), SCENE, {**SLEPT, "slept": "ever"})) == []
    assert listing(put(data(), SCENE, MADE)) == []


def test_a_scene_may_wait_on_one_recipe_made() -> None:
    assert listing(put(with_recipe(), SCENE, {**MADE, "made": "balm"})) == []


def test_a_scene_may_wait_on_the_counters_record_or_its_cause() -> None:
    assert listing(put(data(), SCENE, {"record": "counter", "is": ["poor", "mixed", "kept"]})) == []
    assert listing(put(data(), SCENE, {"record": "cause", "is": ["none", "wrong", "broken", "both"]})) == []


CHECKS: list[tuple[str, Data, list[tuple[str, str]]]] = [
    ("not today or ever", put(data(), SCENE, {**SLEPT, "slept": "yesterday"}), [("scenes[0].when.slept", "bad_value")]),
    ("made an unknown recipe", put(with_recipe(), SCENE, {**MADE, "made": "salt_eel"}), [("scenes[0].when.made", "unknown_id")]),
    ("made unknown state", put(data(), SCENE, {**MADE, "is": ["brewed"]}), [("scenes[0].when.is[0]", "unknown_state")]),
    ("a visit on made", put(data(), VISIT, MADE), [("visits[1].when.is[0]", "unsettled_state"), ("visits[1].when.is[1]", "unsettled_state")]),
    ("unknown state", put(data(), SCENE, {**SLEPT, "is": ["dozing"]}), [("scenes[0].when.is[0]", "unknown_state")]),
    ("unknown shelf", put(data(), SCENE, {"clue": "nowhere", "is": ["seen"]}),
     [("scenes[0].when.clue", "unknown_id")]),
    ("years not spent", put(data(), SCENE, {"years": "owed", "is": ["plain"]}), [("scenes[0].when.years", "bad_value")]),
    ("unknown band", put(data(), SCENE, {"years": "spent", "is": ["white"]}), [("scenes[0].when.is[0]", "unknown_state")]),
    ("a visit on the years", put(data(), VISIT, {"years": "spent", "is": ["plain"]}), [("visits[1].when.is[0]", "unsettled_state")]),
    ("record not counter or cause", put(data(), SCENE, {"record": "shop", "is": ["kept"]}), [("scenes[0].when.record", "unknown_id")]),
    ("unknown record band", put(data(), SCENE, {"record": "counter", "is": ["wrong"]}), [("scenes[0].when.is[0]", "unknown_state")]),
    ("unknown cause", put(data(), SCENE, {"record": "cause", "is": ["kept"]}), [("scenes[0].when.is[0]", "unknown_state")]),
    ("a visit on the record", put(data(), VISIT, {"record": "counter", "is": ["kept"]}), [("visits[1].when.is[0]", "unsettled_state")]),
    ("a visit", put(data(), VISIT, SLEPT), [("visits[1].when.is[0]", "unsettled_state"), ("visits[1].when.is[1]", "unsettled_state")]),
]


@pytest.mark.parametrize("fault", CHECKS, ids=lambda f: f[0])
def test_a_planted_bad_when_fails_the_checks(fault: tuple[str, Data, list[tuple[str, str]]]) -> None:
    _, d, expected = fault
    assert listing(d) == expected
