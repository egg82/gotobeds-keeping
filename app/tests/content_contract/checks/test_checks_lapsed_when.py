"""A `when` on `lapsed` (`content/lapsed_checks.py`): a scene may wait on a visit's promise lapsing, a visit may not, and
each state must be `"never"` or the outcome of a reply of those visits that owes work."""
import pytest

from gotobeds_app.content import check_whens
from tests.content_contract.build import Data, content, data, put

SCENE = ("scenes", 0, "when")
VISIT = ("visits", 1, "when")
LAPSED = {"lapsed": ["ann_visit"], "is": ["o_tea", "never"]}


def _owing() -> Data:
    return put(data(), ("visits", 0, "on_outcome", "o_tea", "hands_over"), "balm")


def listing(d: Data) -> list[tuple[str, str]]:
    return [(p.where, p.reason) for p in check_whens(content(d), {})]


def test_a_scene_may_wait_on_a_promise_lapsing() -> None:
    assert listing(put(_owing(), SCENE, LAPSED)) == []


CHECKS: list[tuple[str, Data, list[tuple[str, str]]]] = [
    ("unknown visit", put(_owing(), SCENE, {**LAPSED, "lapsed": ["ann_visit", "nobody"]}), [("scenes[0].when.lapsed[1]", "unknown_id")]),
    ("a reply that owes nothing", put(_owing(), SCENE, {**LAPSED, "is": ["o_tonic"]}), [("scenes[0].when.is[0]", "unknown_state")]),
    ("a visit", put(_owing(), VISIT, LAPSED), [("visits[1].when.is[0]", "unsettled_state"), ("visits[1].when.is[1]", "unsettled_state")]),
]


@pytest.mark.parametrize("fault", CHECKS, ids=lambda f: f[0])
def test_a_planted_bad_when_fails_the_checks(fault: tuple[str, Data, list[tuple[str, str]]]) -> None:
    _, d, expected = fault
    assert listing(d) == expected
