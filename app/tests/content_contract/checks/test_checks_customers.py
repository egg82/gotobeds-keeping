"""The front room's ordinary customers as content (`engine/content/kinds/customers.py`, `content/customers/checks.py`): the
pool parses, each pool visit is a plain diagnosis placed by the pool alone, and every played day's count can be met."""
from typing import Any

import pytest

from gotobeds_app.content.customers.states import check_pool_states
from gotobeds_app.content.when_checks import beat_states
from gotobeds_app.engine import ContentFormatError, Slot, wanted
from gotobeds_app.services import shipped
from tests.content_contract.build import Data, content, data, line, listing, put, span


def pooled() -> Data:
    """`data()` with Bo's cough in the pool and one customer on day 2's morning, a day none of Bo's beats is on."""
    d = data()
    d["lines"] += [line("bo_ask", "bo", None, spans=[span("This cough", ("feature", "f_cough")), span(", and I'm "),
                                                      span("pale", ("feature", "f_pale"))]), line("bo_ta", "bo", "Ta.")]
    d["visits"].append({"id": "bo_cough", "villager": "bo", "kind": "diagnosis", "source": "draft", "case": "case_a",
                        "leaves": {"missed": "bo_ta"}, "request": ["bo_ask"], "on_outcome": {o: {"meets": m, "line": "bo_ta"} for o, m in
                                                             (("o_tea", "real_problem"), ("o_tonic", "request"), ("o_cordial", "neither"))}})
    d["customers"] = {"pool": [{"visit": "bo_cough", "source": "draft"}], "source": "design"}
    d["days"]["played"].append({"day": 2, "morning": [], "afternoon": [], "night": [], "customers": {"morning": 1}, "source": "design"})
    return d


def test_a_plain_pool_visit_placed_by_the_pool_alone_is_sound_and_parses_to_its_counts() -> None:
    d = pooled()
    assert listing(d) == []
    c = content(d)
    assert c.customers is not None and c.customers.visits == {"bo_cough"} and c.customers.of(None)[0].seasons is None
    assert dict(c.days.played[1].customers) == {Slot.MORNING: 1} and dict(c.days.played[0].customers) == {}


def test_a_story_day_from_the_set_day_brings_fewer_customers_and_other_days_the_written_count() -> None:
    d = pooled()
    d["customers"]["story_days"] = {"from_day": 5, "customers": {"morning": 1}}
    d["days"]["played"] += [{"day": n, "morning": b, "afternoon": [], "night": [], "customers": {"morning": 2}, "source": "design"}
                            for n, b in ((4, ["bo_cough"]), (5, []), (6, ["bo_cough"]))]
    c = content(d)
    got = {p.day: wanted(c, p, Slot.MORNING) for p in c.days.played if p.day > 2}
    assert got == {4: 2, 5: 2, 6: 1}
    assert c.customers is not None and c.customers.story_days is not None and c.customers.story_days.from_day == 5


@pytest.mark.parametrize(("field", "value"), [
    ("due_in_days", 3), ("guided", True), ("hangs", ["ring"]), ("when", {"beat": "dusk", "is": ["seen"]})])
def test_a_pool_visit_that_could_go_on_the_ledger_or_wait_on_the_story_is_not_plain(field: str, value: Any) -> None:
    d = pooled()
    d["visits"][-1][field] = value
    assert ("customers.pool[0].visit", "not_plain", ()) in listing(d)


def test_a_pool_visit_whose_reply_pays_is_not_plain() -> None:
    d = pooled()
    d["visits"][-1]["on_outcome"]["o_tea"]["pays"] = {"mint": 1}
    assert listing(d) == [("customers.pool[0].visit", "not_plain", ())]


def test_a_pool_visit_also_placed_on_a_day_is_placed_twice_and_one_that_is_no_visit_is_unknown() -> None:
    d = pooled()
    d["days"]["played"][0]["night"] = ["bo_cough"]
    assert listing(d) == [("visits[2]", "placed_twice", ())]
    d = pooled()
    d["customers"]["pool"][0]["visit"] = "nobody"
    assert ("customers.pool[0].visit", "unknown_id", ()) in listing(d)


def test_a_season_the_calendar_lacks_is_unknown_and_leaves_the_day_with_no_customers() -> None:
    d = pooled()
    d["customers"]["pool"][0]["seasons"] = ["midsummer"]
    assert listing(d) == [("customers.pool[0].seasons[0]", "unknown_id", ()), ("days.played[1].customers", "no_customers", ())]


def test_a_count_with_no_pool_is_no_customers_and_one_past_the_free_villagers_is_too_many() -> None:
    d = pooled()
    del d["customers"]
    assert listing(d) == [("visits[2]", "unplaced", ()), ("days.played[1].customers", "no_customers", ())]
    d = pooled()
    d["days"]["played"][1]["customers"] = {"morning": 2}
    assert listing(d) == [("days.played[1].customers.morning", "too_many_customers", ())]
    d = pooled()
    d["days"]["played"][0]["customers"] = {"morning": 1}  # Bo is on day 1 already, with his trade
    assert listing(d) == [("days.played[0].customers.morning", "too_many_customers", ())]


@pytest.mark.parametrize(("path", "value", "where", "reason"), [
    (("customers", "pool"), [{"visit": "bo_cough", "source": "draft"}] * 2, "customers.pool[1].visit", "duplicate_id"),
    (("customers", "pool"), [], "customers.pool", "bad_value"),
    (("days", "played", 1, "customers"), {"night": 1}, "days.played[1].customers.night", "unknown_field"),
    (("days", "played", 1, "customers"), {"morning": 0}, "days.played[1].customers.morning", "bad_value"),
])
def test_a_malformed_pool_or_count_is_refused_at_its_path(path: tuple[str | int, ...], value: Any, where: str, reason: str) -> None:
    d = put(pooled(), path, value)
    with pytest.raises(ContentFormatError) as raised:
        content(d)
    assert (raised.value.where, raised.value.reason) == (where, reason)


def test_a_pool_visit_whose_real_problem_outcomes_are_not_its_winners_is_refused() -> None:
    assert listing(pooled()) == []
    for outcome in ("o_tonic", "o_cordial"):
        d = pooled()
        d["visits"][-1]["on_outcome"]["o_tea"]["meets"] = "request"
        d["visits"][-1]["on_outcome"][outcome]["meets"] = "real_problem"
        assert listing(d) == [("customers.pool[0].visit", "meets_not_winner", ())]
    d = pooled()
    d["visits"][-1]["on_outcome"]["o_tonic"]["meets"] = "real_problem"
    assert listing(d) == [("customers.pool[0].visit", "meets_not_winner", ())]


def test_a_pool_visit_with_no_missed_exit_is_refused() -> None:
    assert listing(pooled()) == []
    d = pooled()
    del d["visits"][-1]["leaves"]
    assert listing(d) == [("customers.pool[0].visit", "no_missed_exit", ())]


def test_a_day_asking_for_customers_who_ask_wrong_needs_one_in_its_season_s_pool() -> None:
    d = pooled()
    d["days"]["played"][1]["customers_ask"] = "wrong"
    assert listing(d) == [] and content(d).days.played[1].customers_ask == "wrong"
    d["visits"][-1]["on_outcome"]["o_tonic"]["meets"] = "neither"  # Bo now asks for the right remedy
    assert listing(d) == [("days.played[1].customers_ask", "no_asked_wrong", ())]
    d = put(pooled(), ("days", "played", 1, "customers_ask"), "right")
    with pytest.raises(ContentFormatError) as raised:
        content(d)
    assert (raised.value.where, raised.value.reason) == ("days.played[1].customers_ask", "bad_value")


def test_an_entry_parses_its_events_and_its_when_which_is_one_condition_or_a_list_of_them() -> None:
    d = pooled()
    d["customers"]["pool"][0].update({"events": ["chalk"], "when": [{"beat": "dusk", "is": ["seen"]}, {"beat": "bo_cough", "is": ["seen"]}]})
    pool = content(d).customers
    assert pool is not None
    entry = pool.pool[0]
    assert entry.events == ("chalk",) and entry.when is not None
    assert [c.beat for c in entry.when.conditions] == ["dusk", "bo_cough"]


@pytest.mark.parametrize(("field", "value", "where", "reason"), [
    ("events", ["nobody_comes"], "customers.pool[0].events[0]", "unknown_id"),
    ("when", {"beat": "ghost", "is": ["seen"]}, "customers.pool[0].when", "unknown_id"),
    ("when", {"trust": "bo", "is": ["close"]}, "customers.pool[0].when", "not_a_beat_condition"),
    ("when", [{"beat": "bo_cough", "is": ["seen"]}, {"trust": "bo", "is": ["close"]}], "customers.pool[0].when", "not_a_beat_condition"),
])
def test_an_entry_waiting_on_no_event_or_no_beat_condition_is_refused_at_its_path(field: str, value: Any, where: str, reason: str) -> None:
    d = pooled()
    d["customers"]["pool"][0][field] = value
    assert (where, reason, ()) in listing(d)


@pytest.mark.parametrize(("when", "where"), [
    ({"beat": "dusk", "is": ["seen", "sene"]}, "customers.pool[0].when.is[1]"),
    ([{"beat": "dusk", "is": ["seen"]}, {"beat": "bo_cough", "is": ["declnied"]}], "customers.pool[0].when[1].is[0]"),
])
def test_an_entry_waiting_on_a_state_its_beat_never_stands_in_is_refused(when: Any, where: str) -> None:
    d = pooled()
    d["customers"]["pool"][0]["when"] = when
    assert [(p.where, p.reason) for p in check_pool_states(content(d), {}, {}, {}, {})] == [(where, "unknown_state")]


def test_an_entry_waiting_on_a_beat_no_day_places_is_not_placed() -> None:
    d = pooled()
    d["customers"]["pool"][0]["when"] = {"beat": "bo_cough", "is": ["seen"]}
    assert ("customers.pool[0].when", "not_placed", ()) in listing(d)


def sized() -> Data:
    """`pooled()` with a second, larger size of Bo's cough that opens on the same ask and signs, and a return line and
    return signs for each (visits[2] and visits[3])."""
    d = pooled()
    first = d["visits"][-1]
    d["lines"] += [line("bo_asked", "bo", None, spans=[span("This cough, and "), span("tea", ("condition", "c_tired"))]),
                   signs("bo_signs", ("feature", "f_cough"), ("feature", "f_pale")),
                   signs("bo_back_signs", ("feature", "f_cough"), ("feature", "f_pale")),
                   line("bo_back", "bo", None, spans=[span("It's back, and I'd like "), span("tea", ("condition", "c_tired"))])]
    d["lines"] = [x for x in d["lines"] if x["id"] != "bo_ask"]
    first["request"] = ["bo_asked", "bo_signs"]
    first["again"] = ["bo_back"]
    first["again_signs"] = ["bo_back_signs"]
    second = {**first, "id": "bo_cough_big", "again": ["bo_back"]}
    d["visits"].append(second)
    d["customers"]["pool"].append({"visit": "bo_cough_big", "source": "draft"})
    d["days"]["played"][1]["morning"] = []
    return d


def signs(ident: str, *points: tuple[str, str]) -> Data:
    return line(ident, "bo", None, spans=[span("Signs", *points), span(".")])


def swap(d: Data, new: Data) -> None:
    d["lines"] = [new if x["id"] == new["id"] else x for x in d["lines"]]


def test_a_family_of_two_sizes_each_with_a_return_that_points_where_the_ask_does_is_sound() -> None:
    d = sized()
    assert listing(d) == []
    v = content(d).visit_by_id["bo_cough"]
    assert (v.again, v.again_signs) == (("bo_back",), ("bo_back_signs",))


def test_a_return_with_no_signs_line_is_again_signs_missing_and_its_grid_is_open() -> None:
    d = sized()
    del d["visits"][2]["again_signs"]
    assert listing(d) == [("visits[2].again", "again_signs_missing", ()),
                          ("visits[2].again", "grid_open", ("c_tired", "c_low", "c_sleepless"))]


def test_return_signs_that_drop_a_feature_are_again_signs_span_and_leave_two_standing() -> None:
    d = sized()
    swap(d, signs("bo_back_signs", ("feature", "f_pale")))
    assert listing(d) == [("visits[2].again_signs[0]", "again_signs_span", ()), ("visits[2].again", "grid_open", ("c_low", "c_sleepless")),
                          ("visits[3].again_signs[0]", "again_signs_span", ()), ("visits[3].again", "grid_open", ("c_low", "c_sleepless"))]


def test_a_first_visit_whose_signs_leave_two_standing_is_grid_open_at_the_request() -> None:
    d = sized()
    swap(d, signs("bo_signs", ("feature", "f_cough")))
    got = listing(d)
    assert ("visits[2].request", "grid_open", ("c_tired", "c_sleepless")) in got
    assert ("visits[3].request", "grid_open", ("c_tired", "c_sleepless")) in got


def test_a_size_of_a_family_with_no_return_line_is_again_missing() -> None:
    d = sized()
    del d["visits"][-1]["again"]
    assert ("customers.pool[1].visit", "again_missing", ()) in listing(d)


def test_a_return_that_points_at_another_condition_than_the_ask_is_again_span() -> None:
    d = sized()
    d["lines"][-1] = line("bo_back", "bo", None, spans=[span("It's back, and I'd like "), span("cordial", ("condition", "c_low"))])
    assert ("customers.pool[0].visit", "again_span", ()) in listing(d)


def test_a_recur_gap_parses_and_must_be_a_positive_count() -> None:
    d = pooled()
    d["customers"]["recur_gap"] = 28
    pool = content(d).customers
    assert pool is not None and pool.recur_gap == 28
    d["customers"]["recur_gap"] = 0
    with pytest.raises(ContentFormatError) as raised:
        content(d)
    assert (raised.value.where, raised.value.reason) == ("customers.recur_gap", "bad_value")


def test_a_pool_visit_owing_a_remedy_can_stand_let_go_and_one_owing_nothing_cannot() -> None:
    """`counter/lapsing/let_it_go.py` records `"let_go"` for an ordinary customer's promise let go, so a `when` may name it."""
    lib = shipped()
    assert "let_go" in beat_states(lib.content, {}, {}, "amos_hands_chilblains")
    assert "let_go" not in beat_states(lib.content, {}, {}, "ivy_cough_dry")
