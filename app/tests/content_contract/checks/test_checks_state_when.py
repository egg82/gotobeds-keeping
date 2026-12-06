"""A `when` on this day's slept morning, a shelf's clue or the years spent (`content/returns/`): a scene may wait on it, a visit may
not, and the keys and states must be known."""
import pytest

from gotobeds_app.content import check_whens
from tests.content_contract.build import Data, content, data, put


def listing(d: Data) -> list[tuple[str, str]]:
    return [(p.where, p.reason) for p in check_whens(content(d), {})]

SCENE = ("scenes", 0, "when")
VISIT = ("visits", 1, "when")
SLEPT = {"slept": "today", "is": ["slept", "awake"]}


def test_a_scene_may_wait_on_a_morning_slept_through() -> None:
    assert content(put(data(), SCENE, SLEPT)).scenes[0].when is not None
    assert listing(put(data(), SCENE, SLEPT)) == []


CHECKS: list[tuple[str, Data, list[tuple[str, str]]]] = [
    ("not today", put(data(), SCENE, {**SLEPT, "slept": "ever"}), [("scenes[0].when.slept", "bad_value")]),
    ("unknown state", put(data(), SCENE, {**SLEPT, "is": ["dozing"]}), [("scenes[0].when.is[0]", "unknown_state")]),
    ("unknown shelf", put(data(), SCENE, {"clue": "nowhere", "is": ["seen"]}),
     [("scenes[0].when.clue", "unknown_id")]),
    ("years not spent", put(data(), SCENE, {"years": "owed", "is": ["plain"]}), [("scenes[0].when.years", "bad_value")]),
    ("unknown band", put(data(), SCENE, {"years": "spent", "is": ["white"]}), [("scenes[0].when.is[0]", "unknown_state")]),
    ("a visit on the years", put(data(), VISIT, {"years": "spent", "is": ["plain"]}), [("visits[1].when.is[0]", "unsettled_state")]),
    ("a visit", put(data(), VISIT, SLEPT), [("visits[1].when.is[0]", "unsettled_state"), ("visits[1].when.is[1]", "unsettled_state")]),
]


@pytest.mark.parametrize("fault", CHECKS, ids=lambda f: f[0])
def test_a_planted_bad_when_fails_the_checks(fault: tuple[str, Data, list[tuple[str, str]]]) -> None:
    _, d, expected = fault
    assert listing(d) == expected
