"""The load-time checks on a visit's `when`: unknown beats and states, states that do not last, and a gated visit placed
before the calendar could show it truly."""
import copy
from typing import Any

import pytest

from gotobeds_app.content import check_whens, threadings_from_data
from gotobeds_app.engine import CERTAIN_DAYS
from tests.content_contract.build import content, data, entry, listing, problems, put

DUE = 5
"""`ann_visit`'s `due_in_days` in the build's data; it is placed on day 1."""


def gated(day: int, states: list[str] | None = None) -> dict[str, Any]:
    """The build's data plus `ann_back`, a copy of `ann_visit` coming only while `ann_visit` stands in `states`, on `day`."""
    d = data()
    back = copy.deepcopy(entry(d, "visits", "ann_visit")) | {"id": "ann_back", "guided": False}
    back["when"] = {"beat": "ann_visit", "is": states or ["o_tea", "none"]}
    d["visits"].append(back)
    d["days"]["played"].append({"day": day, "morning": ["ann_back"], "afternoon": [], "night": [], "source": "draft"})
    return d


FIRST_TRUE_DAY = 1 + DUE + CERTAIN_DAYS + 1


def whens(d: dict[str, Any]) -> list[tuple[str, str]]:
    return [(p.where, p.reason) for p in check_whens(content(d), threadings_from_data(d["threadings"]))]


def test_a_gated_visit_placed_once_its_beat_is_settled_and_shown_is_sound():
    d = gated(FIRST_TRUE_DAY)
    assert problems(d) == () and whens(d) == []


def test_a_gated_visit_the_calendar_would_show_before_its_beat_settles_is_too_soon():
    assert whens(gated(FIRST_TRUE_DAY - 1)) == [("visits[2].when", "when_too_soon")]


def test_a_visit_when_naming_no_beat_is_an_unknown_id():
    d = put(data(), ("visits", 0, "when"), {"beat": "nobody", "is": ["o_tea"]})
    assert ("visits[0].when.beat", "unknown_id", ()) in listing(d)


@pytest.mark.parametrize("state", ["traded", "seen", "o_nothing"])
def test_a_state_the_beat_never_stands_in_is_unknown(state: str):
    assert whens(gated(FIRST_TRUE_DAY, ["o_tea", state])) == [("visits[2].when.is[1]", "unknown_state")]


@pytest.mark.parametrize("state", ["unmet", "open"])
def test_a_state_the_beat_leaves_again_is_unsettled(state: str):
    assert whens(gated(FIRST_TRUE_DAY, [state])) == [("visits[2].when.is[0]", "unsettled_state")]


def _ask(d: dict[str, Any]) -> dict[str, Any]:
    """`d` with an ask visit `ann_ask` from Ann on day 1's night, each pick owing the ring `r1` (case `ring_a`)."""
    d["lines"].append({"id": "ann_pick", "speaker": "ann", "mood": "neutral", "text": "Go on.", "source": "draft"})
    d["rings"] = [{"id": "r1", "name": "R", "subject": "R", "strip": "R", "villager": "ann", "kept": None, "threading": "ring_a", "due": "05-01", "holders": ["ann"], "source": "draft"}]
    reply = {"meets": "request", "line": "ann_tea", "works": "r1", "asker": "ann"}
    d["visits"].append({"id": "ann_ask", "villager": "ann", "kind": "ask", "source": "draft", "due_in_days": 3,
                        "opening": ["ann_plain"], "picks": [{"outcome": "p1", "name": "Yes", "lines": ["ann_pick"]},
                                                            {"outcome": "p2", "name": "No", "lines": ["ann_pick"]}],
                        "on_outcome": {"p1": reply, "p2": reply}})
    d["days"]["played"][0]["night"] = ["ann_ask"]
    return d


@pytest.mark.parametrize("state,known", [("left", True), ("none", True), ("owed", True), ("o_kept", True),
                                         ("p2", False), ("open", False), ("traded", False)])
def test_an_ask_records_its_threading_outcome_or_left_and_is_never_open(state: str, known: bool):
    d = put(_ask(data()), ("scenes", 0, "when"), {"beat": "ann_ask", "is": [state]})
    assert listing(d) == []
    assert (whens(d) == [("scenes[0].when.is[0]", "unknown_state")]) is not known


def test_a_diagnosis_reply_owing_a_keeping_records_the_threading_outcome_not_its_own():
    d = _ask(data())
    entry(d, "visits", "ann_visit")["on_outcome"]["o_tonic"] |= {"works": "r1", "asker": "ann"}
    d["scenes"][0]["when"] = {"beat": "ann_visit", "is": ["o_kept", "o_tea", "o_cordial", "owed", "o_tonic"]}
    assert whens(d) == [("scenes[0].when.is[4]", "unknown_state")]
