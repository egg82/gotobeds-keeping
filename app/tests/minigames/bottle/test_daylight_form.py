"""A new daylight form is a data row plus its rules entry in `FORMS`, with no new plumbing (`counter/daylight.py`): a stub
kind registered here is performed by the same `Daylight` command, with the same refusals, price and result as the bottle,
and the content checks hold it to what holds for every kind (`content/daylight/checks.py`)."""
from dataclasses import dataclass
from typing import Any

import pytest

from gotobeds_app.content.daylight import check_daylight
from gotobeds_app.engine import FORMS, SERVE_HOURS, Called, Choose, Daylight, Refused, World, apply, content_from_data, counter
from tests.back_room_contract.build import Case
from gotobeds_app.engine.endings.fixed import fixed_everything
from tests.ending_contract.shipped_walk import fates_met, shipped_world
from tests.minigames.bottle.test_counter_bottle import BAND, bottle_content, here
from tests.minigames.bottle.test_counter_bottle import world as bottle_world
from tests.visits_contract.build import calendar, refusal


@dataclass(frozen=True)
class Stub:
    """A made-up form's case: any plan of two steps performs it, using up what the plan names."""
    reaches: tuple[str, ...] = ("harm",)
    guided: bool = True
    binds: tuple[str, ...] = ()

    def seal(self, plan: tuple[str, ...], /) -> Called:
        if len(plan) != 2:
            raise Refused("stub_short")
        return Called("stub_done", ())


def stubbed() -> dict[str, Any]:
    data = bottle_content()
    reply = data["visits"][0]["on_outcome"].pop("band_called")
    data["visits"][0]["on_outcome"]["stub_done"] = {**reply, "daylight": {"kind": "stub", "case": "s1"}}
    data["visits"][0]["picks"][0]["outcome"] = "stub_done"
    return data


def world() -> World:
    return World(calendar(), content_from_data(stubbed()), {"case": Case()}, {}, {}, {})


@pytest.fixture(autouse=True)
def register(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setitem(FORMS, "stub", lambda w: {"s1": Stub()})


def test_a_stub_kind_is_performed_by_the_one_command() -> None:
    w = world()
    before = here(w)
    after = apply(before, Daylight("v_wil", ("a", "b")), w)
    assert after.hours_left == before.hours_left - SERVE_HOURS
    assert after.results[-1] == ("v_wil", "stub_done") and counter(after, w) is None
    assert after.ledger == () and after.wall == before.wall


def test_it_has_the_refusals_every_form_has() -> None:
    w = world()
    assert refusal(here(w), Choose("v_wil", "stub_done"), w) == "daylight_pick"
    assert refusal(here(w), Daylight("v_wil", ("a",)), w) == "stub_short"
    assert refusal(here(w), Daylight("nobody", ("a", "b")), w) == "not_here"


def test_the_checks_hold_it_like_any_kind() -> None:
    w = world()
    assert check_daylight(w.content, {"stub": {"s1": Stub()}}) == ()
    [bad] = check_daylight(w.content, {"stub": {"s1": Stub(("harm", "animal", "thing", "animal"))}})
    assert (bad.where, bad.reason, bad.detail) == ("visits[0].on_outcome.stub_done.daylight.case", "not_harm", ("animal", "thing"))
    assert [p.reason for p in check_daylight(w.content, {"stub": {}})] == ["unknown_id"]


def test_a_kind_with_no_rules_entry_is_unknown(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delitem(FORMS, "stub")
    assert [(p.where, p.reason) for p in check_daylight(world().content, {"stub": {"s1": Stub()}})] == [
        ("visits[0].on_outcome.stub_done.daylight.kind", "unknown_form")]


def test_an_everyday_bottle_works_nothing_that_rules_out_everyone_else_all_right() -> None:
    w = bottle_world()
    before = fates_met(here(w))
    assert fixed_everything(before, shipped_world())
    after = apply(before, Daylight("v_wil", BAND), w)
    assert after.workings == before.workings and fixed_everything(after, shipped_world())
