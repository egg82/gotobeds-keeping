"""A smoke spares one herb or names one `wish`, never both and never neither (docs/decisions/workings.md, "A working may
win with a side effect"). With a wish the bundle records `wish_kept` or `wish_lost`, each a reply of the visit, and the
smoke twin rule reads the wish as its own role. Fixture: the tests' three-reed smoke (`test_smoke.py`) with the rue as
the wish, so lighting and doing nothing else burns it."""
from typing import Any

from gotobeds_app.content import Problem
from gotobeds_app.content.forgettings import HearthSmoke, check_forgettings
from gotobeds_app.content.forgettings.shapes import answers
from gotobeds_app.engine import Daylight, World, apply, content_from_data
from gotobeds_app.minigames import forget
from tests.back_room_contract.build import Case
from tests.minigames.bottle.test_counter_bottle import bottle_content, here
from tests.minigames.forget.test_smoke import refused, smoke_data
from tests.visits_contract.build import calendar


def wish_data() -> dict[str, Any]:
    return smoke_data() | {"spare": [], "wish": "rue", "outcomes": {"wish_kept": "kept", "wish_lost": "lost"}}


def wished() -> forget.Case:
    return forget.case_from_data(wish_data())


def test_a_smoke_names_a_wish_in_place_of_the_spare() -> None:
    case = wished()
    assert case.smoke and case.wish == "rue" and case.spare == ()
    assert refused(wish_data() | {"spare": ["rue"], "wish": "mint", "burn": ["sage"]}) == ("wish", "bad_value"), "both"
    assert refused(smoke_data() | {"spare": []}) == ("spare", "bad_value"), "neither"


def test_lighting_alone_loses_the_wish_and_wetting_it_keeps_it() -> None:
    case = wished()
    assert forget.commit(case, forget.Plan("sage", None, None)).outcome == "lost"
    assert forget.commit(case, forget.Plan("sage", "rue", None)).outcome == "kept"
    assert forget.commit(case, forget.Plan("sage", None, "mint_rue")).outcome == "kept"
    check = forget.check_case(case)
    assert check.ok, check.failures


def test_the_twin_rule_reads_the_wish_as_its_own_role() -> None:
    shapes = answers(wished())
    assert ("reed/burn", "reed/wish", "-") in shapes
    assert not any("free" in repr(s) for s in shapes)


def world(on_outcome: dict[str, str]) -> World:
    data = bottle_content()
    reply = data["visits"][0]["on_outcome"].pop("band_called")
    data["visits"][0]["on_outcome"] = {k: {**reply, "line": line, "daylight": {"kind": "smoke", "case": "s1", "miss": "m"}}
                                       for k, line in on_outcome.items()}
    data["visits"][0]["picks"][0]["outcome"] = next(iter(on_outcome))
    return World(calendar(), content_from_data(data), {"case": Case()}, smokes={"s1": HearthSmoke(wished())})


def test_the_counter_records_the_wish_outcome_of_the_plan() -> None:
    w = world({"kept": "l", "lost": "m"})
    assert apply(here(w), Daylight("v_wil", ("sage", "", "")), w).results[-1] == ("v_wil", "lost")
    assert apply(here(w), Daylight("v_wil", ("sage", "rue", "")), w).results[-1] == ("v_wil", "kept")


def test_both_wish_outcomes_must_be_replied_and_either_key_is_no_mismatch() -> None:
    assert check_forgettings(world({"kept": "l", "lost": "m"}).content, {"s1": wished()}) == ()
    assert check_forgettings(world({"kept": "l"}).content, {"s1": wished()}) == (
        Problem("visits[0].on_outcome.kept.daylight.case", "outcome_unreplied", ("lost",)),)
    assert check_forgettings(world({"kept": "l", "other": "m"}).content, {"s1": wished()}) == (
        Problem("visits[0].on_outcome.kept.daylight.case", "outcome_unreplied", ("lost",)),
        Problem("visits[0].on_outcome.other.daylight.case", "outcome_mismatch"))
