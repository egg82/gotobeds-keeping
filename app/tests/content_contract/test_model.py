"""The parsed model: field values, defaults for the optional keys, and the derived `Line` and `Visit` views."""
import dataclasses
from typing import Any

import pytest

from gotobeds_app.engine import Piece, Slot, Span, Supply
from tests.content_contract.build import GONE, content, data, put
from tests.content_contract.test_format import refused


def test_every_kind_keeps_its_entries_in_data_order() -> None:
    c = content(data())
    assert [v.id for v in c.villagers] == ["ann", "bo"]
    assert [i.id for i in c.ingredients] == ["mint", "fern"]
    assert [r.id for r in c.remedies] == ["balm"]
    assert [x.id for x in c.lines][:3] == ["ann_ask", "ann_plain", "ann_tonic"]
    assert [v.id for v in c.visits] == ["ann_visit", "bo_visit"]
    assert [s.id for s in c.scenes] == ["dusk"]


def test_a_villager_carries_its_fields_and_an_absent_portrait_is_none() -> None:
    ann, bo = content(data()).villagers
    assert (ann.id, ann.name, ann.role, ann.portrait, ann.source) == ("ann", "Ann", "patron", "ann", "bible")
    assert (bo.role, bo.portrait, bo.source) == ("regular", None, "design")


def test_an_ingredient_carries_its_supplies_and_explicit_values() -> None:
    fern = content(data()).ingredients[1]
    assert fern.supplies == (Supply("herb_bed", None), Supply("event", "carter"), Supply("forage", "ann"))
    assert (fern.kept, fern.on_hand, fern.icon, fern.name, fern.source) == (True, 2, "fern", "Fern", "design")


def test_an_ingredients_optional_keys_default_to_not_kept_none_on_hand_and_no_icon() -> None:
    mint = content(data()).ingredients[0]
    assert mint.supplies == (Supply("trade", "bo"),)
    assert (mint.kept, mint.on_hand, mint.icon) == (False, 0, None)


def test_on_hand_zero_is_allowed_and_kept_false_is_explicit_false() -> None:
    d = put(put(data(), ("ingredients", 1, "on_hand"), 0), ("ingredients", 1, "kept"), False)
    fern = content(d).ingredients[1]
    assert (fern.on_hand, fern.kept) == (0, False)


def test_a_counter_remedy_carries_id_name_and_source() -> None:
    balm = content(data()).remedies[0]
    assert (balm.id, balm.name, balm.source) == ("balm", "Balm", "draft")


def test_a_plain_text_line_is_one_span_pointing_at_nothing() -> None:
    line = content(data()).lines[1]
    assert line.spans == (Span("She coughs.", (), None),)
    assert (line.id, line.speaker, line.mood, line.source) == ("ann_plain", "ann", "neutral", "draft")


def test_a_spanned_line_keeps_its_spans_in_order_with_points_and_cues() -> None:
    line = content(data()).lines[0]
    assert [s.text for s in line.spans] == ["Something ", "for her", " and a ", "yawn", " for "]
    assert line.spans[1].points_at == (Piece("condition", "c_tired"), Piece("condition", "c_low"))
    assert (line.spans[3].cue, line.spans[3].points_at) == ("yawn", (Piece("feature", "f_pale"),))
    assert line.spans[4].points_at == (Piece("remedy", "r_tea"),)
    assert [s.cue for s in line.spans] == [None, None, None, "yawn", None]
    assert line.spans[0].points_at == ()


def test_line_text_joins_the_spans_in_order() -> None:
    c = content(data())
    assert c.lines[0].text == "Something for her and a yawn for "
    assert c.lines[1].text == "She coughs."


def test_every_mood_and_speaker_is_kept_as_given() -> None:
    for mood in ("neutral", "glad", "worried", "sheepish", "cross"):
        d = put(data(), ("lines", 1, "mood"), mood)
        assert content(d).lines[1].mood == mood
    assert content(data()).lines[6].speaker == "shop"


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


def test_a_diagnosis_visit_may_have_an_empty_opening_and_a_scene_no_lines() -> None:
    d = put(put(data(), ("visits", 0, "opening"), []), ("scenes", 0, "lines"), [])
    c = content(d)
    assert c.visits[0].opening == () and c.scenes[0].lines == ()


def test_a_trade_visit_carries_opening_offers_wants_and_empty_diagnosis_fields() -> None:
    v = content(data()).visits[1]
    assert (v.kind, v.villager, v.opening, v.offers, v.wants) == ("trade", "bo", ("bo_hi",), ("mint",), ("balm",))
    assert (v.case, v.request, dict(v.on_outcome), v.guided, v.due_in_days) == (None, (), {}, False, None)


def test_visit_lines_are_opening_then_request_then_each_reply_in_data_order() -> None:
    c = content(data())
    assert c.visits[0].lines == ("shop_says", "ann_ask", "ann_plain", "ann_tea", "ann_tonic", "ann_cordial")
    assert c.visits[1].lines == ("bo_hi",)


def test_reply_order_follows_the_data_not_the_outcome_names() -> None:
    d = data()
    d["visits"][0]["on_outcome"] = dict(reversed(list(d["visits"][0]["on_outcome"].items())))
    assert content(d).visits[0].lines[-3:] == ("ann_cordial", "ann_tonic", "ann_tea")


def test_a_scene_carries_cast_lines_and_source_in_order() -> None:
    s = content(data()).scenes[0]
    assert (s.id, s.cast, s.lines, s.source) == ("dusk", ("bo", "ann"), ("scene_line", "shop_says"), "design")


def test_played_days_key_their_beats_by_slot_in_data_order() -> None:
    d = data()
    put(d, ("days", "played", 0, "afternoon"), ["bo_visit", "ann_visit"])
    day = content(d).days.played[0]
    assert day.day == 1 and day.source == "design"
    assert day.beats[Slot.MORNING] == ("ann_visit",)
    assert day.beats[Slot.AFTERNOON] == ("bo_visit", "ann_visit")
    assert day.beats[Slot.NIGHT] == ()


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


def test_played_days_in_strictly_ascending_day_order_parse_with_gaps() -> None:
    d = data()
    d["days"]["played"] += [{**d["days"]["played"][0], "day": 4, "morning": []},
                            {**d["days"]["played"][0], "day": 9, "morning": []}]
    assert [p.day for p in content(d).days.played] == [1, 4, 9]


@pytest.mark.parametrize("days", [[2, 1], [1, 1], [1, 3, 2]])
def test_played_days_not_strictly_ascending_are_bad_value_at_the_offending_day(days: list[int]) -> None:
    d = data()
    d["days"]["played"] = [{"day": n, "morning": [], "afternoon": [], "night": [], "source": "draft"} for n in days]
    error = refused(d)
    first_bad = next(i for i in range(1, len(days)) if days[i] <= days[i - 1])
    assert (error.where, error.reason) == (f"days.played[{first_bad}].day", "bad_value")


def test_unplaced_beats_carry_beat_week_and_source() -> None:
    u = content(data()).days.unplaced[0]
    assert (u.beat, u.week, u.source) == ("dusk", 1, "draft")


def test_empty_played_and_unplaced_lists_parse() -> None:
    d = put(data(), ("days",), {"played": [], "unplaced": []})
    days = content(d).days
    assert (days.played, days.unplaced) == ((), ())


def test_values_are_frozen() -> None:
    c = content(data())
    with pytest.raises(dataclasses.FrozenInstanceError):
        setattr(c.villagers[0], "name", "x")
    with pytest.raises(dataclasses.FrozenInstanceError):
        setattr(c.visits[0], "guided", False)
    assert isinstance(c.villagers, tuple) and isinstance(c.lines, tuple) and isinstance(c.visits[0].request, tuple)


def test_the_replies_and_the_slot_beats_cannot_be_changed_either() -> None:
    c = content(data())
    with pytest.raises(TypeError):
        replies: Any = c.visits[0].on_outcome
        replies["o_new"] = replies["o_tea"]
    with pytest.raises(TypeError):
        beats: Any = c.days.played[0].beats
        beats[Slot.NIGHT] = ("x",)


def test_parsing_does_not_change_the_input() -> None:
    d = data()
    before = repr(d)
    content(d)
    assert repr(d) == before
