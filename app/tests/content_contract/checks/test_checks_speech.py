"""Check 2, speech: who says each line, lines nothing says, and linked lines outside any request."""
from typing import Any

import pytest

from tests.content_contract.build import Data, data, line, listing, put, span


def test_the_sound_set_has_no_problems() -> None:
    assert listing(data()) == []


def test_a_diagnosis_line_by_someone_else_is_wrong_speaker_at_the_visit_and_line() -> None:
    for slot, where in [(("lines", 1, "speaker"), "visits[0]:ann_plain"),   # a request line
                        (("lines", 4, "speaker"), "visits[0]:ann_tea"),     # a reply line
                        (("lines", 6, "speaker"), "visits[0]:shop_says")]:  # an opening line (shop_says is also a scene line)
        d = put(data(), slot, "bo")
        assert (where, "wrong_speaker", ()) in listing(d), where


def test_a_trade_lines_speaker_must_be_the_visits_villager_or_the_shop() -> None:
    assert listing(put(data(), ("lines", 5, "speaker"), "ann")) == [("visits[1]:bo_hi", "wrong_speaker", ())]
    assert listing(put(data(), ("lines", 5, "speaker"), "shop")) == []


def test_the_shop_may_speak_in_any_visit() -> None:
    d = put(data(), ("lines", 1, "speaker"), "shop")
    assert listing(d) == []


def test_a_scene_line_may_be_spoken_by_any_of_the_cast_and_the_shop_but_not_a_villager_outside_it() -> None:
    d = data()
    d["villagers"].append({"id": "cy", "name": "Cy", "role": "regular", "source": "draft"})
    put(d, ("lines", 7, "speaker"), "ann")
    assert listing(d) == []
    put(d, ("lines", 7, "speaker"), "cy")
    assert listing(d) == [("scenes[0]:scene_line", "wrong_speaker", ())]


def test_a_line_said_by_two_beats_is_checked_in_each() -> None:
    d = data()
    d["scenes"][0]["cast"] = ["bo"]  # shop_says is the shop's: fine in both; ann_tea is ann's
    d["scenes"][0]["lines"] = ["scene_line", "ann_tea"]
    assert listing(d) == [("scenes[0]:ann_tea", "wrong_speaker", ())]


def test_a_line_no_visit_or_scene_says_is_unused_at_the_line() -> None:
    d = data()
    d["lines"].append(line("orphan", "ann", "Hello?"))
    assert listing(d) == [("lines[8]", "unused_line", ())]


def _drop_trade_opening(d: Data) -> None:
    d["visits"][1]["opening"] = ["shop_says"]


def _drop_diagnosis_opening(d: Data) -> None:
    d["visits"][0]["opening"] = []
    d["scenes"][0]["lines"] = ["scene_line"]


def _drop_request(d: Data) -> None:
    d["visits"][0]["request"] = ["ann_ask"]


def _drop_reply(d: Data) -> None:
    d["visits"][0]["on_outcome"]["o_tea"]["line"] = "ann_tonic"


def _drop_scene_line(d: Data) -> None:
    d["scenes"][0]["lines"] = ["shop_says"]


SAYING: list[tuple[Any, str]] = [
    (_drop_trade_opening, "lines[5]"),       # bo_hi
    (_drop_diagnosis_opening, "lines[6]"),   # shop_says
    (_drop_request, "lines[1]"),             # ann_plain
    (_drop_reply, "lines[4]"),               # ann_tea
    (_drop_scene_line, "lines[7]"),          # scene_line
]


@pytest.mark.parametrize("drop, where", SAYING, ids=lambda x: x if isinstance(x, str) else x.__name__)
def test_a_line_counts_as_said_by_an_opening_a_request_a_reply_or_a_scene(drop: Any, where: str) -> None:
    assert listing(data()) == []
    d = data()
    drop(d)
    assert (where, "unused_line", ()) in listing(d)


def test_unused_lines_come_in_data_order() -> None:
    d = data()
    d["lines"] += [line("zz", "ann", "a"), line("aa", "ann", "b")]
    assert [w for w, r, _ in listing(d) if r == "unused_line"] == ["lines[8]", "lines[9]"]


def test_a_linked_line_outside_every_request_is_links_outside_request_at_the_line() -> None:
    d = data()
    d["lines"].append(line("loose", "ann", spans=[span("x", ("feature", "f_pale"))]))
    d["scenes"][0]["lines"].append("loose")
    assert ("lines[8]", "links_outside_request", ()) in listing(d)


def test_a_linked_line_is_fine_in_the_request_of_any_diagnosis_visit() -> None:
    d = data()
    second = {**d["visits"][0], "id": "ann_again", "request": ["ann_plain"], "opening": []}
    d["lines"].append(line("alt", "ann", spans=[span("x", ("feature", "f_pale"), ("feature", "f_cough"))]))
    second["request"] = ["alt"]
    d["visits"].append(second)
    d["days"]["unplaced"].append({"beat": "ann_again", "week": 2, "source": "draft"})
    assert listing(d) == []


def test_a_linked_line_in_an_opening_or_a_reply_is_outside_the_request() -> None:
    d = data()
    d["lines"].append(line("loose", "ann", spans=[span("x", ("feature", "f_pale"))]))
    put(d, ("visits", 0, "opening"), ["loose"])
    assert ("lines[8]", "links_outside_request", ()) in listing(d)
    put(d, ("visits", 0, "opening"), ["shop_says"])
    put(d, ("visits", 0, "on_outcome", "o_tea", "line"), "loose")
    assert ("lines[8]", "links_outside_request", ()) in listing(d)


def test_spans_that_point_at_nothing_are_not_linked_even_when_outside_a_request() -> None:
    d = data()
    d["lines"].append(line("loose", "ann", spans=[span("x"), span("y", cue="yawn")]))
    d["scenes"][0]["lines"].append("loose")
    assert listing(d) == []


def test_an_unused_linked_line_is_unused_not_links_outside_request() -> None:
    d = data()
    d["lines"].append(line("loose", "ann", spans=[span("x", ("feature", "f_pale"))]))
    assert listing(d) == [("lines[8]", "unused_line", ())]


def test_speech_problems_come_before_the_per_line_problems() -> None:
    d = data()
    d["lines"].append(line("loose", "ann", "x"))
    put(d, ("lines", 5, "speaker"), "ann")
    assert [r for _, r, _ in listing(d)] == ["wrong_speaker", "unused_line"]


def test_a_visit_with_an_unknown_villager_still_gets_speech_checks_against_nobody() -> None:
    got = listing(put(data(), ("visits", 1, "villager"), "nobody"))
    assert [(w, r) for w, r, _ in got if r == "wrong_speaker"] == [("visits[1]:bo_hi", "wrong_speaker")]
