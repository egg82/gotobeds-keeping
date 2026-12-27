"""The parsed model: field values, defaults for the optional keys, and the derived `Visit.lines`."""

import pytest

from gotobeds_app.engine import Piece, Supply
from tests.content_contract.build import GONE, content, data, put
from tests.content_contract.test_format import refused


def test_an_ingredient_carries_its_supplies_and_explicit_values() -> None:
    fern = content(data()).ingredients[1]
    assert fern.supplies == (Supply("herb_bed", None), Supply("event", "carter"), Supply("forage", "ann"))
    assert (fern.kept, fern.on_hand, fern.icon, fern.name, fern.source) == (True, 2, "fern", "Fern", "design")


def test_an_ingredients_optional_keys_default_to_not_kept_none_on_hand_and_no_icon() -> None:
    mint = content(data()).ingredients[0]
    assert mint.supplies == (Supply("trade", "bo"),)
    assert (mint.kept, mint.on_hand, mint.icon) == (False, 0, None)


def test_a_spanned_line_keeps_its_spans_in_order_with_points_and_cues() -> None:
    line = content(data()).lines[0]
    assert [s.text for s in line.spans] == ["Something ", "for her", " and a ", "yawn", " for "]
    assert line.spans[1].points_at == (Piece("condition", "c_tired"), Piece("condition", "c_low"))
    assert (line.spans[3].cue, line.spans[3].points_at) == ("yawn", (Piece("feature", "f_pale"),))
    assert line.spans[4].points_at == (Piece("remedy", "r_tea"),)
    assert [s.cue for s in line.spans] == [None, None, None, "yawn", None]
    assert line.spans[0].points_at == ()


def test_a_diagnosis_visit_carries_its_case_request_replies_and_flags() -> None:
    v = content(data()).visits[0]
    assert (v.id, v.villager, v.kind, v.source) == ("ann_visit", "ann", "diagnosis", "bible")
    assert (v.case, v.guided, v.due_in_days) == ("case_a", True, 5)
    assert (v.opening, v.request) == (("shop_says",), ("ann_ask", "ann_plain"))
    assert (v.offers, v.wants) == ((), ())
    assert {k: (r.meets, r.line) for k, r in v.on_outcome.items()} == {
        "o_tea": ("real_problem", "ann_tea"), "o_tonic": ("request", "ann_tonic"), "o_cordial": ("neither", "ann_cordial"),
    }


def test_a_diagnosis_visits_optional_keys_default_to_unguided_no_due_date_no_opening() -> None:
    d = data()
    for key in ("guided", "due_in_days", "opening"):
        put(d, ("visits", 0, key), GONE)
    v = content(d).visits[0]
    assert (v.guided, v.due_in_days, v.opening) == (False, None, ())


def test_visit_lines_are_opening_then_request_then_each_reply_in_data_order() -> None:
    c = content(data())
    assert c.visits[0].lines == ("shop_says", "ann_ask", "ann_plain", "ann_tea", "ann_tonic", "ann_cordial")
    assert c.visits[1].lines == ("bo_hi",)


def test_each_slot_list_lands_in_its_own_slot() -> None:
    d = put(data(), ("days", "played", 0), {"day": 3, "morning": ["m"], "afternoon": ["a"], "night": ["n"],
                                           "source": "draft"})
    beats = content(d).days.played[0].beats
    assert {slot.value: ids for slot, ids in beats.items()} == {"morning": ("m",), "afternoon": ("a",), "night": ("n",)}


def test_ends_arc_defaults_to_false_and_is_read_when_given() -> None:
    d = data()
    assert content(d).days.played[0].ends_arc is False
    put(d, ("days", "played", 0, "ends_arc"), True)
    assert content(d).days.played[0].ends_arc is True
    put(d, ("days", "played", 0, "ends_arc"), False)
    assert content(d).days.played[0].ends_arc is False


@pytest.mark.parametrize("days", [[2, 1], [1, 1], [1, 3, 2]])
def test_played_days_not_strictly_ascending_are_bad_value_at_the_offending_day(days: list[int]) -> None:
    d = data()
    d["days"]["played"] = [{"day": n, "morning": [], "afternoon": [], "night": [], "source": "draft"} for n in days]
    error = refused(d)
    first_bad = next(i for i in range(1, len(days)) if days[i] <= days[i - 1])
    assert (error.where, error.reason) == (f"days.played[{first_bad}].day", "bad_value")
