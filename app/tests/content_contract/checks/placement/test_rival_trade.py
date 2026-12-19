"""A `when` on `rival_trade` (`content/offers/rival_trade.py`): the trade it names must be a trade for the one scarce remedy,
its states must be known, and a beat the calendar lists may not sit within the calendar's reach of the rival trade. A
`stops_by` scene is listed on the calendar, so it may not wait on a state still unsettled; a `stops_by` scene needs a cast."""
import copy

import pytest

from gotobeds_app.content import check_whens
from gotobeds_app.engine.content.error import ContentFormatError
from tests.content_contract.build import Data, content, data, put

WHEN = ("scenes", 0, "when")
AT = "scenes[0].when"
GATE = {"rival_trade": "bo_visit", "is": ["untraded"]}


def stands(scene_day: int = 40) -> Data:
    """Two trades want the one `balm` the shop starts with and no recipe makes: `bo_visit` on day 1 and `cy_visit` on day 1
    too; a `stops_by` scene of `bo` waits on `bo_visit` being untraded and is placed on `scene_day`."""
    d = data()
    d["remedies"][0]["on_hand"] = 1
    d["visits"].append({"id": "cy_visit", "villager": "bo", "kind": "trade", "source": "draft", "opening": ["bo_hi"],
                        "offers": ["fern"], "wants": ["balm"]})
    d["days"]["played"][0]["afternoon"].append("cy_visit")
    d["scenes"][0].update({"cast": ["bo"], "stops_by": True, "when": copy.deepcopy(GATE)})
    d["days"]["unplaced"] = []
    d["days"]["played"].append({"day": scene_day, "morning": [], "afternoon": ["dusk"], "night": [], "source": "design"})
    return d


def listing(d: Data) -> list[tuple[str, str]]:
    return [(p.where, p.reason) for p in check_whens(content(d), {})]


def test_a_scene_that_stops_by_may_wait_on_the_trade_being_untraded() -> None:
    assert content(stands()).scenes[0].stops_by
    assert listing(stands()) == []


def with_gate(**change: object) -> Data:
    d = stands()
    put(d, WHEN, {**GATE, **change})
    return d


def too_soon() -> Data:
    return stands(scene_day=2)


def waiting() -> Data:
    """The same scene waiting on the state of a returning asker, which no calendar can know days ahead."""
    return put(stands(), WHEN, {"asked": "ann", "is": ["asked"]})


def scarce_no_more() -> Data:
    d = stands()
    d["remedies"][0]["on_hand"] = 2
    return d


CHECKS: list[tuple[str, Data, list[tuple[str, str]]]] = [
    ("a trade that is no visit", with_gate(rival_trade="nobody"), [(f"{AT}.rival_trade", "unknown_id")]),
    ("a visit that is no trade", with_gate(rival_trade="ann_visit"), [(f"{AT}.rival_trade", "unknown_id")]),
    ("a remedy the shop holds two of", scarce_no_more(), [(f"{AT}.rival_trade", "not_scarce")]),
    ("an unknown state", put(stands(), (*WHEN, "is"), ["untraded", "gone"]),
     [(f"{AT}.is[1]", "unknown_state")]),
    ("a scene listed too soon after the rival trade", too_soon(), [("scenes[0].when", "when_too_soon")]),
]


@pytest.mark.parametrize("fault", CHECKS, ids=lambda f: f[0])
def test_a_planted_bad_rival_trade_when_fails_the_checks(fault: tuple[str, Data, list[tuple[str, str]]]) -> None:
    _, d, expected = fault
    assert listing(d) == expected


def test_a_stops_by_scene_waiting_on_an_unsettled_state_fails_the_checks() -> None:
    assert listing(waiting()) == [(f"{AT}.is[0]", "unsettled_state")]


def test_a_scene_that_stops_by_with_no_cast_is_refused_when_the_content_loads() -> None:
    d = put(stands(), ("scenes", 0, "cast"), [])
    with pytest.raises(ContentFormatError) as caught:
        content(d)
    assert (caught.value.where, caught.value.reason) == ("scenes[0].stops_by", "bad_value")
