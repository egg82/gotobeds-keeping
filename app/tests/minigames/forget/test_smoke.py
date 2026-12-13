"""A smoke is a forgetting case read a second way (`content/forgettings/cases.py`, `HearthSmoke`; `FORMS["smoke"]`): its herbs hold
effects, not memories, so the `Daylight` command binds it at the counter for the serve hour and burns nothing of the
shopkeeper's. A bundle that does not do it is the daylight forms' `MISS`; a smoke is never owed at night."""
from typing import Any

import pytest

from gotobeds_app.content import Problem
from gotobeds_app.content.daylight import check_daylight
from gotobeds_app.content.forgettings import HearthSmoke, check_forgettings
from gotobeds_app.engine import MISS, SERVE_HOURS, Daylight, Refused, Slot, World, apply, content_from_data, counter, forget_work, new_game
from gotobeds_app.engine.counter.news import opening_lines
from gotobeds_app.minigames import forget
from tests.back_room_contract.build import Case
from gotobeds_app.engine.endings.fixed import fixed_everything
from tests.ending_contract.shipped_walk import fates_met, shipped_world
from tests.minigames.bottle.test_counter_bottle import bottle_content, here
from tests.minigames.forget.sample import RULE, tie
from tests.sim_contract.lib import library
from tests.visits_contract.build import calendar, refusal


def smoke_data(outcome: str = "bound") -> dict[str, Any]:
    def sprig(ident: str, kind: str, x: int, **extra: Any) -> dict[str, Any]:
        return {"id": ident, "short": ident.title(), "kind": kind, "rule": RULE, "at": {"x": x, "y": 4}, "effect": f"{ident} smoke", **extra}
    return {"id": "s1", "herbs": [sprig("sage", "reed", 16), sprig("mint", "reed", 50), sprig("rue", "reed", 84)],
            "ties": [tie("sage", "mint"), tie("mint", "rue")], "burn": ["sage", "mint"], "spare": ["rue"], "outcomes": {"done": outcome}}


def smoke(outcome: str = "bound") -> forget.Case:
    return forget.case_from_data(smoke_data(outcome))


def refused(data: dict[str, Any]) -> tuple[str, str]:
    with pytest.raises(forget.CaseFormatError) as e:
        forget.case_from_data(data)
    return e.value.where, e.value.reason


def test_a_smokes_herbs_hold_effects_and_the_case_says_so() -> None:
    assert smoke().smoke and smoke().herb("rue").effect == "rue smoke" and smoke().herb("rue").memory is None
    assert not forget.case_from_data({**smoke_data(), "herbs": [{k: v for k, v in h.items() if k != "effect"} | {"memory": "m"}
                                                                  for h in smoke_data()["herbs"]]}).smoke


def test_a_herb_holds_a_memory_or_an_effect_and_a_case_is_one_kind() -> None:
    both = smoke_data()
    both["herbs"][0]["memory"] = "m"
    assert refused(both) == ("herbs[0].effect", "bad_value")
    neither = smoke_data()
    del neither["herbs"][0]["effect"]
    assert refused(neither) == ("herbs[0].memory", "not_a_memory")
    mixed = smoke_data()
    mixed["herbs"][1] = {k: v for k, v in mixed["herbs"][1].items() if k != "effect"} | {"memory": "m"}
    assert refused(mixed) == ("herbs", "mixed_readings")


def test_a_smoke_spares_exactly_one_herb_and_has_no_wish() -> None:
    none: dict[str, Any] = smoke_data() | {"spare": []}
    assert refused(none) == ("spare", "bad_value")
    two = smoke_data() | {"burn": ["sage"], "spare": ["mint", "rue"]}
    assert refused(two) == ("spare", "bad_value")
    wish = smoke_data() | {"burn": ["sage"], "spare": ["rue"], "wish": "mint", "outcomes": {"wish_kept": "a", "wish_lost": "b"}}
    assert refused(wish) == ("wish", "bad_value")


def world(case: forget.Case = smoke(), key: str = "bound") -> World:
    data = bottle_content()
    reply = data["visits"][0]["on_outcome"].pop("band_called")
    data["visits"][0]["on_outcome"][key] = {**reply, "daylight": {"kind": "smoke", "case": "s1", "miss": "m"}}
    data["visits"][0]["picks"][0]["outcome"] = key
    return World(calendar(), content_from_data(data), {"case": Case()}, smokes={"s1": HearthSmoke(case)})


def test_it_is_bound_at_the_counter_for_the_serve_hour_and_costs_no_memory() -> None:
    w = world()
    before = here(w)
    after = apply(before, Daylight("v_wil", ("sage", "rue", "")), w)
    assert after.hours_left == before.hours_left - SERVE_HOURS
    assert after.results[-1] == ("v_wil", "bound") and counter(after, w) is None
    assert after.forgotten == before.forgotten and after.ledger == () and forget_work(after, w) == ()


def test_a_smoke_records_no_forgetting_and_leaves_everyone_else_all_right_open() -> None:
    w = world()
    before = fates_met(here(w))
    assert fixed_everything(before, shipped_world())
    after = apply(before, Daylight("v_wil", ("sage", "rue", "")), w)
    assert after.workings == before.workings and fixed_everything(after, shipped_world())


def test_a_bundle_that_does_not_do_it_is_refused_for_nothing_as_a_miss() -> None:
    w, state = world(), here(world())
    for plan in (("sage", "", ""), ("mint", "", ""), ("sage", "mint", "mint_rue")):
        assert refusal(state, Daylight("v_wil", plan), w) == MISS
    with pytest.raises(Refused) as missed:
        apply(state, Daylight("v_wil", ("sage", "", "")), w)
    assert missed.value.line == "m", "the refusal carries the reply's miss line for the asker to say"
    assert refusal(state, Daylight("v_wil", ("", "", "")), w) == "unknown_herb"
    assert refusal(state, Daylight("v_wil", ("sage", "nope", "")), w) == "unknown_herb"
    assert refusal(state, Daylight("v_wil", ("sage", "", "nope")), w) == "unknown_tie"
    assert not HearthSmoke(smoke()).guided, "with no guide, its miss needs the asker's line"


def test_a_smoke_works_on_no_one_and_records_its_replys_key() -> None:
    w = world()
    assert check_daylight(w.content, {"smoke": {"s1": HearthSmoke(smoke())}}) == ()
    assert check_forgettings(w.content, {"s1": smoke()}) == ()
    assert check_forgettings(w.content, {"s1": smoke("other")}) == (
        Problem("visits[0].on_outcome.bound.daylight.case", "outcome_mismatch"),
        Problem("visits[0].on_outcome.bound.daylight.case", "outcome_unreplied", ("other",)))


def test_a_smoke_is_never_owed_at_night_and_a_forgetting_is_never_smoked() -> None:
    data = bottle_content()
    reply = data["visits"][0]["on_outcome"].pop("band_called")
    data["visits"][0]["on_outcome"]["bound"] = {"meets": "request", "line": "l", "forgets": "s1"}
    data["visits"][0]["picks"][0]["outcome"] = "bound"
    data["visits"][0]["due_in_days"] = 3
    assert reply
    night = content_from_data(data)
    assert check_forgettings(night, {"s1": smoke()}) == (Problem("visits[0].on_outcome.bound.forgets", "everyday_forgotten"),)
    memory = forget.case_from_data({**smoke_data(), "herbs": [{k: v for k, v in h.items() if k != "effect"} | {"memory": "m"}
                                                                for h in smoke_data()["herbs"]]})
    assert check_forgettings(world(memory).content, {"s1": memory}) == (Problem("visits[0].on_outcome.bound.daylight.case", "not_smoke"),)


def test_the_shipped_smokes_are_solved_on_the_real_content() -> None:
    cases = library().forgettings
    spared = {"wilf_sickroom": (6, 48, "rue", "sets off a cough"), "bells_sickroom": (9, 100, "rue", "sets off a cough"),
              "amos_sickroom": (12, 80, "myrtle", "gives Amos a headache"), "ivy_sickroom": (4, 80, "green", "sets off a cough")}
    for case_id, (winners, plans, herb, effect) in spared.items():
        check = forget.check_case(cases[case_id])
        assert (len(check.winners), len(check.plans), check.failures) == (winners, plans, ()), case_id
        named = (cases[case_id].wish,) if case_id == "amos_sickroom" else cases[case_id].spare
        assert cases[case_id].smoke and named == (herb,) and cases[case_id].herb(herb).effect == effect
    assert (cases["amos_sickroom"].spare, cases["amos_sickroom"].wish) == ((), "myrtle")
    assert all(cases[c].wish is None for c in spared if c != "amos_sickroom")
    assert cases["wilf_sickroom"].guide is not None and all(cases[c].guide is None for c in list(spared)[1:])
    assert set(library().world().smokes) == set(spared)
    assert not set(library().world().forgettings) & set(spared)


def test_each_smoke_is_the_first_beat_of_an_afternoon_that_writes_no_customers() -> None:
    played = library().content.played_by_day
    for day, visit in ((54, "wilf_smoke"), (247, "lettice_smoke"), (254, "amos_smoke"), (268, "ivy_smoke")):
        assert played[day].beats[Slot.AFTERNOON][0] == visit
        assert played[day].customers.get(Slot.AFTERNOON, 0) == 0


def test_amos_names_the_myrtle_on_a_page_of_his_offer_before_the_pick() -> None:
    world = library().world()
    lines = opening_lines(new_game(1, world), world, world.content.visit_by_id["amos_smoke"])
    assert lines.index("amos_smoke_myrtle") < lines.index("amos_smoke_beer")
