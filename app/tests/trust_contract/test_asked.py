"""A `when` on a villager's asking, and a `when` of several conditions (`engine/content/__init__.py`, the scene format;
`content/__init__.py`, `check_whens`): `{"asked": id, "is": ["never"|"asked"]}` holds by whether that villager has
asked for a keeping the shop promised; a list of conditions holds only while every one does; and the load checks name
an unknown villager, an unknown state and a visit waiting on asking, at the condition's own path."""
from dataclasses import replace
from typing import Any

import pytest

from gotobeds_app.content import check_whens
from gotobeds_app.engine import ContentFormatError, Next, When, counter, scene_from_data
from tests.trust_contract.build import afternoon_beats, data, with_trust, world
from tests.visits_contract.build import do, place

BOTH = [{"trust": "pat", "is": ["close"]}, {"asked": "pat", "is": ["never"]}]


def _both(asked: tuple[tuple[str, str], ...], trust: int) -> list[str]:
    d = data()
    d["scenes"][0]["when"] = BOTH
    w = world(d)
    state = replace(with_trust(place(w, 1, "afternoon"), trust), asked=asked)
    out: list[str] = []
    while (beat := counter(state, w)) is not None:
        out.append(beat)
        state = do(state, w, Next())
    return out


@pytest.mark.parametrize(("asked", "trust", "comes"), [
    ((), 5, True), ((("r", "shop"),), 5, True), ((("r", "pat"),), 5, False), ((), 0, False), ((("r", "pat"),), 0, False),
])
def test_a_list_of_conditions_holds_only_while_every_one_does(asked: tuple[tuple[str, str], ...], trust: int,
                                                              comes: bool) -> None:
    assert ("s_close" in _both(asked, trust)) is comes


def test_asked_reads_the_villagers_own_asking_only() -> None:
    d = data()
    d["scenes"][0]["when"] = {"asked": "pat", "is": ["asked"]}
    w = world(d)
    base = place(w, 1, "afternoon")
    assert counter(base, w) is None
    assert counter(replace(base, asked=(("r", "pat"),)), w) == "s_close"


def test_asked_with_a_keeping_reads_who_asked_for_that_ring_alone() -> None:
    d = data()
    d["scenes"][0]["when"] = {"asked": "pat", "keeping": "r", "is": ["asked"]}
    w = world(d)
    base = place(w, 1, "afternoon")
    assert counter(replace(base, asked=(("r", "pat"),)), w) == "s_close"
    assert counter(replace(base, asked=(("r", "shop"), ("q", "pat"))), w) is None, "her asking for another ring is not this one"


def test_a_list_parses_into_its_first_condition_and_the_rest() -> None:
    assert scene_from_data(_scene(BOTH)).when == When(None, ("close",), trust="pat",
                                                      also=(When(None, ("never",), asked="pat"),))
    assert afternoon_beats(world(), 5) == ["s_close"]  # the plain trust scene still comes alone


def _scene(when: Any) -> dict[str, Any]:
    return {"id": "s", "cast": [], "lines": [], "source": "draft", "when": when}


MALFORMED: list[tuple[Any, str]] = [
    ([], "when"),
    ([{"asked": "pat", "trust": "pat", "is": ["never"]}], "when[0]"),
    ([{"trust": "pat", "is": ["close"]}, {"asked": "pat", "is": []}], "when[1].is"),
    ([{"trust": "pat", "is": ["close"]}, [{"asked": "pat", "is": ["never"]}]], "when[1]"),
    ([{"trust": "pat", "keeping": "r", "is": ["close"]}], "when[0].keeping"),
]


@pytest.mark.parametrize(("when", "where"), MALFORMED)
def test_a_malformed_list_is_refused_at_the_condition(when: Any, where: str) -> None:
    with pytest.raises(ContentFormatError) as raised:
        scene_from_data(_scene(when))
    assert raised.value.where == where


def _checked(d: dict[str, Any]) -> list[tuple[str, str]]:
    return [(p.where, p.reason) for p in check_whens(world(d).content, {})]


def test_a_sound_list_passes_the_checks() -> None:
    d = data()
    d["scenes"][0]["when"] = BOTH
    assert _checked(d) == []


@pytest.mark.parametrize(("second", "found"), [
    ({"asked": "nobody", "is": ["never"]}, [("scenes[0].when[1].asked", "unknown_id")]),
    ({"asked": "pat", "is": ["sometimes"]}, [("scenes[0].when[1].is[0]", "unknown_state")]),
    ({"trust": "pat", "is": ["fond"]}, [("scenes[0].when[1].is[0]", "unknown_state")]),
])
def test_each_condition_is_checked_at_its_own_path(second: dict[str, Any], found: list[tuple[str, str]]) -> None:
    d = data()
    d["scenes"][0]["when"] = [BOTH[0], second]
    assert _checked(d) == found


@pytest.mark.parametrize(("asker", "keeping", "found"), [
    ("pat", "r", []), ("pat", "nope", [("scenes[0].when.keeping", "unknown_id")]),
    ("shop", "r", [("scenes[0].when.keeping", "unknown_id")]),
])
def test_a_keeping_must_be_one_some_reply_lets_the_villager_ask_for(asker: str, keeping: str,
                                                                      found: list[tuple[str, str]]) -> None:
    d = data()
    for v in d["visits"]:
        v["on_outcome"]["o_renew"]["asker"] = asker
    d["scenes"][0]["when"] = {"asked": "pat", "keeping": keeping, "is": ["asked"]}
    assert _checked(d) == found


def test_a_visit_may_not_wait_on_asking() -> None:
    d = data()
    d["visits"][1]["when"] = {"asked": "pat", "is": ["never", "asked"]}
    assert _checked(d) == [("visits[1].when.is[0]", "unsettled_state"), ("visits[1].when.is[1]", "unsettled_state")]
