"""A promise that lapsed is read only by a scene whose `when` holds on that lapse and not on the same visit let go or turned
down (#1085; `content/offers/asker_echo.py`, `check_lapse_echoes`): the shipped readers that fail it are exactly the held
ones, a reader that tells the lapse apart clears its entry, and one shared with `left` or `declined` does not."""
import copy
import json
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import Any

import pytest

from gotobeds_app.content.load import CONTENT_KINDS, DATA, OPTIONAL_CONTENT_KINDS, kind_path
from gotobeds_app.content.offers.asker_echo import check_lapse_echoes, shipped_held
from gotobeds_app.engine import content_from_data

Change = Callable[[dict[str, Any]], None]
NONE_HELD: Mapping[str, Any] = {"held": []}


@pytest.fixture(scope="module")
def shipped_data() -> Mapping[str, Any]:
    paths = {kind: kind_path(DATA, kind) for kind in (*CONTENT_KINDS, *OPTIONAL_CONTENT_KINDS)}
    return {kind: json.loads(Path(path).read_text()) for kind, path in paths.items() if kind in CONTENT_KINDS or path.exists()}


@pytest.fixture
def unread(shipped_data: Mapping[str, Any]) -> Callable[..., set[tuple[str, str]]]:
    """The (visit, outcome) of each `no_lapse_echo` on the shipped data with `change` applied, nothing held."""
    def run(change: Change = lambda data: None) -> set[tuple[str, str]]:
        data = copy.deepcopy(dict(shipped_data))
        change(data)
        content = content_from_data(data)
        found: set[tuple[str, str]] = set()
        for p in check_lapse_echoes(content, NONE_HELD):
            assert p.reason == "no_lapse_echo"
            index, outcome = p.where.removeprefix("visits[").split("].on_outcome.")
            found.add((content.visits[int(index)].id, outcome))
        return found
    return run


def _held() -> set[tuple[str, str]]:
    return {(h["visit"], h["outcome"]) for h in shipped_held()["held"]}


def _rewhen(scene_id: str, when: dict[str, Any]) -> Change:
    def change(data: dict[str, Any]) -> None:
        next(s for s in data["scenes"] if s["id"] == scene_id)["when"] = when
    return change


TOM = ("tom_forget", "tom_forget_owed")
WAT = ("wat_kit_renewal", "wat_renew")


def test_the_shipped_unread_lapses_are_exactly_the_held_ones(unread: Callable[..., set[tuple[str, str]]]) -> None:
    found = unread()
    assert len(found) > 5, "the check would pass on nothing"
    assert sorted(found - _held()) == [], "a promise's lapse reads like a refusal: give it a line of its own"
    assert sorted(_held() - found) == [], "a held lapse now has its reader (or is gone): take it off lapse_held.json"


def test_the_shipped_content_with_its_held_list_has_no_problem(shipped_data: Mapping[str, Any]) -> None:
    assert list(check_lapse_echoes(content_from_data(shipped_data))) == []


def test_a_reader_shared_with_left_does_not_read_the_lapse(unread: Callable[..., set[tuple[str, str]]]) -> None:
    assert TOM in unread() and TOM in unread(_rewhen("echo_tom_forget_lapsed", {"beat": "tom_forget", "is": ["left", "none"]}))


def test_an_ask_reader_on_none_alone_tells_the_lapse_apart(unread: Callable[..., set[tuple[str, str]]]) -> None:
    assert TOM not in unread(_rewhen("echo_tom_forget_lapsed", {"beat": "tom_forget", "is": ["none"]}))


def test_a_lapsed_reader_tells_the_lapse_apart_and_one_naming_never_does_not(unread: Callable[..., set[tuple[str, str]]]) -> None:
    lapsed = {"lapsed": ["tom_forget"], "is": ["tom_forget_owed"]}
    assert TOM not in unread(_rewhen("echo_tom_forget_lapsed", lapsed))
    assert TOM in unread(_rewhen("echo_tom_forget_lapsed", {**lapsed, "is": ["never", "tom_forget_owed"]}))


def test_a_read_lapse_goes_red_once_its_reader_also_takes_declined(unread: Callable[..., set[tuple[str, str]]]) -> None:
    assert WAT not in unread()
    assert WAT in unread(_rewhen("echo_wat_kit_renewal_lapsed", {"beat": "wat_kit_renewal", "is": ["none", "declined"]}))


def test_each_promise_of_a_visit_needs_its_own_reader(unread: Callable[..., set[tuple[str, str]]]) -> None:
    gone = unread(_rewhen("echo_sedge_girl_promised", {"lapsed": ["wat_sedge_rings"], "is": ["never"]}))
    assert {k for v, k in gone if v == "wat_sedge_rings"} == {"girl_release"}


GRAN = ("bryony_keep_gran", "bryony_asked")


def _own_line(data: dict[str, Any]) -> None:
    scene = next(s for s in data["scenes"] if s["id"] == "echo_gran_lapsed")
    scene["lines"] = [*scene["lines"], "echo_gran_lapsed_own"]


def test_a_lapse_reader_playing_only_the_lines_of_a_refusal_reader_does_not_count(unread: Callable[..., set[tuple[str, str]]]) -> None:
    assert GRAN in unread()


def test_a_lapse_reader_with_a_line_of_its_own_counts(unread: Callable[..., set[tuple[str, str]]]) -> None:
    assert GRAN not in unread(_own_line)


def test_a_held_lapse_that_is_now_read_is_stale(shipped_data: Mapping[str, Any]) -> None:
    data = copy.deepcopy(dict(shipped_data))
    _rewhen("echo_tom_forget_lapsed", {"beat": "tom_forget", "is": ["none"]})(data)
    found = [(p.where, p.reason) for p in check_lapse_echoes(content_from_data(data))]
    assert found == [("lapse_held.tom_forget.tom_forget_owed", "held_lapse_echo")]
