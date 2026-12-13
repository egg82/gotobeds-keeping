"""An everyday bottle may name one `side` subject (docs/decisions/workings.md, "A working may win with a side effect"): a
bottle that catches the goal and that subject too, in the goal's mood, is sealed with the side's outcome. Only the clean
winners count for the win share, the layers and `same_answer`; the side subject is an animal or thing of the asker's
household, never a person. Fixture: the laid stable bottle (`test_laid.py`) naming the horse, so forgetting the pins
catches him too."""
import copy
from typing import Any

import pytest

from gotobeds_app.content import Problem
from gotobeds_app.content.callings import BottleCalling, check_callings
from gotobeds_app.content.callings.cases import callings_from_data
from gotobeds_app.content.daylight import check_daylight
from gotobeds_app.engine import ContentFormatError, Daylight, World, apply, content_from_data
from gotobeds_app.minigames.bottle import (CaseFormatError, Plan, case_from_data, check_case, seal, side_winners, winners)
from tests.back_room_contract.build import Case
from tests.minigames.bottle.sample import first_data, item, subject
from tests.minigames.bottle.test_counter_bottle import bottle_content, here
from tests.minigames.bottle.test_laid import LAID, SALT_HONEY_PINS, SALT_PINS_HONEY
from tests.visits_contract.build import calendar

NO_PINS = ("own_water", "chestnut", "salt", "honey")


def data() -> dict[str, Any]:
    d = copy.deepcopy(LAID)
    d["subjects"][0]["kind"] = "harm"
    d["subjects"][1]["kind"] = "animal"
    del d["items"][4]["ingredient"]
    return {**d, "side": {"subject": "horse", "outcome": "laid_stable_horse"}}


def codes(d: dict[str, Any]) -> tuple[str, str]:
    with pytest.raises(CaseFormatError) as e:
        case_from_data(d)
    return e.value.where, e.value.reason


def test_forgetting_the_pins_catches_the_side_subject_too_and_seals_with_its_outcome() -> None:
    case = case_from_data(data())
    out = seal(case, Plan(NO_PINS))
    assert (out.kind, out.outcome) == ("called", "laid_stable_horse")
    assert seal(case, Plan(SALT_PINS_HONEY)).outcome == "laid_stable_made"
    plain = case_from_data({k: v for k, v in data().items() if k != "side"})
    assert seal(plain, Plan(NO_PINS)).kind == "uncalled", "without the field the same bottle is a miss"


def test_a_side_bottle_must_catch_the_goal_too_in_the_goals_mood() -> None:
    case = case_from_data(data())
    assert seal(case, Plan(("own_water", "chestnut", "honey"))).kind == "uncalled", "the horse alone"
    assert seal(case, Plan(("own_water", "chestnut", "salt"))).kind == "uncalled", "road and horse, angry"


def test_the_clean_winners_and_share_are_unchanged_and_the_side_winner_exists() -> None:
    case = case_from_data(data())
    check = check_case(case)
    assert check.ok, check.failures
    assert sorted(winners(case)) == sorted([SALT_PINS_HONEY, SALT_HONEY_PINS]) == sorted(check.winners)
    assert abs(check.win_share - 2 / 6) < 1e-9
    assert side_winners(case) == (NO_PINS,)


def test_a_side_no_bottle_can_reach_fails_the_case() -> None:
    d = data()
    d["subjects"].append({**subject("cat", living=True), "kind": "animal"})
    d["side"]["subject"] = "cat"
    case = case_from_data(d)
    assert side_winners(case) == ()
    assert "unreachable_side" in check_case(case).failures
    assert "unreachable_side" not in check_case(case_from_data({k: v for k, v in d.items() if k != "side"})).failures


@pytest.mark.parametrize("side, where, reason", [
    ({"subject": "ghost", "outcome": "x"}, "side.subject", "unknown_id"),
    ({"subject": "road", "outcome": "x"}, "side.subject", "bad_value"),
    ({"subject": "horse", "outcome": "laid_stable_made"}, "side.outcome", "same_outcome"),
    ({"subject": "horse"}, "side.outcome", "missing_field"),
    ({"subject": "horse", "outcome": "x", "more": 1}, "side.more", "unknown_field"),
])
def test_a_side_that_does_not_fit_the_case_is_refused(side: dict[str, Any], where: str, reason: str) -> None:
    assert codes({**data(), "side": side}) == (where, reason)


def side_content() -> dict[str, Any]:
    content = bottle_content()
    reply = content["visits"][0]["on_outcome"]["band_called"]
    content["visits"][0]["picks"][0]["outcome"] = "laid_stable_made"
    content["visits"][0]["on_outcome"] = {
        "laid_stable_made": {**reply, "daylight": {"kind": "bottle", "case": "laid_stable", "miss": "m"}},
        "laid_stable_horse": {**reply, "line": "m", "daylight": {"kind": "bottle", "case": "laid_stable", "miss": "m"}}}
    return content


def calling(d: dict[str, Any]) -> dict[str, BottleCalling]:
    return {"laid_stable": BottleCalling(None, case_from_data(d), everyday=True)}


def test_the_counter_records_the_side_outcome_and_concludes_on_its_reply() -> None:
    w = World(calendar(), content_from_data(side_content()), {"case": Case()}, {}, {}, calling(data()))
    after = apply(here(w), Daylight("v_wil", NO_PINS), w)
    assert after.results[-1] == ("v_wil", "laid_stable_horse")
    clean = apply(here(w), Daylight("v_wil", SALT_PINS_HONEY), w)
    assert clean.results[-1] == ("v_wil", "laid_stable_made")


def test_the_side_outcome_must_be_replied_and_a_side_key_is_no_mismatch() -> None:
    content = content_from_data(side_content())
    assert check_callings(content, calling(data())) == ()
    unreplied = side_content()
    del unreplied["visits"][0]["on_outcome"]["laid_stable_horse"]
    assert check_callings(content_from_data(unreplied), calling(data())) == (
        Problem("visits[0].on_outcome.laid_stable_made.daylight.case", "outcome_unreplied", ("laid_stable_horse",)),)
    plain = {k: v for k, v in data().items() if k != "side"}
    assert check_callings(content, calling(plain)) == (
        Problem("visits[0].on_outcome.laid_stable_horse.daylight.case", "outcome_mismatch"),)


@pytest.mark.parametrize("kind, bad", [("animal", False), ("thing", False), ("villager", True), ("harm", True)])
def test_the_side_subject_is_an_animal_or_thing_never_a_person(kind: str, bad: bool) -> None:
    d = data()
    d["subjects"][1]["kind"] = kind
    found = check_callings(content_from_data(side_content()), calling(d))
    assert found == ((Problem("callings[0].side", "side_not_household", (kind,)),) if bad else ())


def test_the_daylight_check_exempts_the_side_subject_and_nothing_else() -> None:
    content = content_from_data(side_content())
    assert check_daylight(content, {"bottle": calling(data())}) == ()
    reached = data()
    reached["subjects"][0]["kind"] = "animal"
    found = check_daylight(content, {"bottle": calling(reached)})
    assert Problem("visits[0].on_outcome.laid_stable_made.daylight.case", "not_harm", ("animal",)) in found


def test_same_answer_reads_clean_winners_only() -> None:
    side = data()
    band = first_data()
    del band["guide"]
    band["id"] = "band"
    band["items"] = [item("own_water", "call", calls=["band"]), item("chestnut", "narrow", calls=["band"]),
                     item("salt", "gentle"), item("honey", "block")]
    band["subjects"] = [subject("band")]
    band["layers"] = 4
    callings = {"laid_stable": BottleCalling(None, case_from_data(side), everyday=True),
                "band": BottleCalling(None, case_from_data(band), everyday=True)}
    kinds = {k: {tuple(c.case.item(x).kind for x in w) for w in winners(c.case)} for k, c in callings.items()}
    side_kinds = {tuple(callings["laid_stable"].case.item(x).kind for x in w) for w in side_winners(callings["laid_stable"].case)}
    assert side_kinds & kinds["band"], "the probe can fail: the side shape is the other case's clean answer"
    assert not kinds["laid_stable"] & kinds["band"]
    assert [p for p in check_callings(content_from_data(side_content()), callings) if p.reason == "same_answer"] == []


def test_only_an_everyday_bottle_may_name_a_side() -> None:
    assert callings_from_data([{**data(), "everyday": True, "source": "draft"}])["laid_stable"].case.side is not None
    with pytest.raises(ContentFormatError) as e:
        callings_from_data([{**data(), "ring": "r", "source": "draft"}])
    assert (e.value.where, e.value.reason) == ("callings[0].side", "bad_value")
