"""Every serious case has an ailment-keyed echo for `left` and `missed`, and every `harms` reply a `harmed` echo
(docs/decisions/counter.md, "A serious case let down is echoed by its ailment"). The ones not yet placed are the held list
`serious_held.json`, which only shrinks: a gap beyond it is red, and so is a held entry that has its echo."""
import json
from dataclasses import replace

from gotobeds_app.content.cases import serious_of
from gotobeds_app.content.customers.serious import HELD_FILE, check_serious_echoes, echo_gaps, shipped_held
from gotobeds_app.content.load import DATA
from gotobeds_app.engine import Content, When
from gotobeds_app.services import shipped

LIB = shipped()
SERIOUS = serious_of(json.loads((DATA / "cases.json").read_text(encoding="utf-8")))
ECHO = When(None, ("left", "missed"), pool="hob", ailment="festered")


def _found(content: Content, held: frozenset[tuple[str, str, str]]) -> list[tuple[str, tuple[str, ...]]]:
    return [(p.reason, p.detail) for p in check_serious_echoes(content, LIB.cases, SERIOUS, held)]


def test_the_shipped_gaps_are_exactly_the_held_list() -> None:
    held = shipped_held()
    assert len(held) == 19 and echo_gaps(LIB.content, LIB.cases, SERIOUS) == held
    assert _found(LIB.content, held) == []
    assert ("ivy", "", "harmed") in held, "control: the harm echo is held too"


def test_an_empty_held_list_turns_every_gap_red() -> None:
    assert len(_found(LIB.content, frozenset())) == len(shipped_held())


def test_a_case_beyond_the_held_list_is_red() -> None:
    gone = ("wilf", "chest_fever", "missed")
    assert _found(LIB.content, shipped_held() - {gone}) == [("no_serious_echo", gone)]


def test_a_held_entry_that_has_its_echo_is_red_until_its_line_goes() -> None:
    scene = next(s for s in LIB.content.scenes if s.id == "echo_hob_left_1")
    placed = replace(scene, id="echo_hob_festered", when=ECHO)
    content = replace(LIB.content, scenes=(*LIB.content.scenes, placed))
    held = shipped_held()
    assert _found(content, held) == [("held_serious_echo", ("hob", "festered", r)) for r in ("left", "missed")]
    assert _found(content, held - {("hob", "festered", "left"), ("hob", "festered", "missed")}) == []


def test_a_held_entry_the_content_does_not_reach_is_not_checked() -> None:
    assert _found(LIB.content, shipped_held() | {("hob", "dropsy", "left")}) == []
    assert _found(replace(LIB.content, customers=None), shipped_held()) == []


def test_the_held_file_lists_each_entry_once() -> None:
    held = json.loads(HELD_FILE.read_text(encoding="utf-8"))["held"]
    assert len({(h["villager"], h["ailment"], h["result"]) for h in held}) == len(held)
