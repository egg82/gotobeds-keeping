"""Every serious case has an ailment-keyed echo for `left` and `missed`, and every `harms` reply a `harmed` echo
(docs/decisions/counter.md, "A serious case let down is echoed by its ailment"). None are held (`serious_held.json` is empty and may only
shrink): a gap is red, and so is a held entry that has its echo."""
import json
from dataclasses import replace

from gotobeds_app.content.cases import serious_of
from gotobeds_app.content.customers.serious import HELD_FILE, check_serious_echoes, echo_gaps, shipped_held
from gotobeds_app.content.load import DATA
from gotobeds_app.engine import Content
from gotobeds_app.services import shipped

LIB = shipped()
SERIOUS = serious_of(json.loads((DATA / "cases.json").read_text(encoding="utf-8")))


def _found(content: Content, held: frozenset[tuple[str, str, str]]) -> list[tuple[str, tuple[str, ...]]]:
    return [(p.reason, p.detail) for p in check_serious_echoes(content, LIB.cases, SERIOUS, held)]


def _without(scene_id: str) -> Content:
    return replace(LIB.content, scenes=tuple(s for s in LIB.content.scenes if s.id != scene_id))


def test_every_serious_ending_has_its_echo_and_the_held_list_is_empty() -> None:
    assert shipped_held() == frozenset() and echo_gaps(LIB.content, LIB.cases, SERIOUS) == frozenset()
    assert _found(LIB.content, shipped_held()) == []
    assert _found(LIB.content, frozenset({("hob", "festered", "left")})) != [], "control: a held entry with its echo is red"


def test_a_case_with_no_echo_is_red_against_the_empty_held_list() -> None:
    content = _without("echo_wilf_chest_missed_1")
    assert echo_gaps(content, LIB.cases, SERIOUS) == {("wilf", "chest_fever", "missed")}
    assert _found(content, shipped_held()) == [("no_serious_echo", ("wilf", "chest_fever", "missed"))]
    assert _found(_without("echo_ivy_foxglove_harmed"), shipped_held()) == [("no_serious_echo", ("ivy", "", "harmed"))]


def test_a_held_entry_that_has_its_echo_is_red_until_its_line_goes() -> None:
    held = frozenset({("hob", "festered", "left"), ("hob", "festered", "missed")})
    assert _found(LIB.content, held) == [("held_serious_echo", ("hob", "festered", r)) for r in ("left", "missed")]
    assert _found(LIB.content, frozenset()) == []


def test_a_held_entry_the_content_does_not_reach_is_not_checked() -> None:
    assert _found(LIB.content, shipped_held() | {("hob", "dropsy", "left")}) == []
    assert _found(replace(LIB.content, customers=None), shipped_held()) == []


def test_the_held_file_lists_each_entry_once() -> None:
    held = json.loads(HELD_FILE.read_text(encoding="utf-8"))["held"]
    assert len({(h["villager"], h["ailment"], h["result"]) for h in held}) == len(held)
