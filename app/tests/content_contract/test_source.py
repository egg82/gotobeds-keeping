"""`source`: every entry carries `bible`, `design` or `draft`, and nothing else is accepted, at any kind."""
import pytest

from tests.content_contract.build import GONE, content, data, put
from tests.content_contract.test_format import refused

HOMES: list[tuple[tuple[str | int, ...], str]] = [
    (("villagers", 0, "source"), "villagers[0].source"),
    (("ingredients", 1, "source"), "ingredients[1].source"),
    (("remedies", 0, "source"), "remedies[0].source"),
    (("lines", 0, "source"), "lines[0].source"),
    (("lines", 2, "source"), "lines[2].source"),
    (("visits", 0, "source"), "visits[0].source"),
    (("visits", 1, "source"), "visits[1].source"),
    (("scenes", 0, "source"), "scenes[0].source"),
    (("days", "played", 0, "source"), "days.played[0].source"),
    (("days", "unplaced", 0, "source"), "days.unplaced[0].source"),
]


@pytest.mark.parametrize("path, where", HOMES, ids=[w for _, w in HOMES])
@pytest.mark.parametrize("value", ["bible", "design", "draft"])
def test_each_documented_source_is_accepted(path: tuple[str | int, ...], where: str, value: str) -> None:
    content(put(data(), path, value))


@pytest.mark.parametrize("path, where", HOMES, ids=[w for _, w in HOMES])
@pytest.mark.parametrize("value", ["rumour", "Bible", "DRAFT", " draft"])
def test_any_other_source_is_bad_value_at_the_source(path: tuple[str | int, ...], where: str, value: str) -> None:
    error = refused(put(data(), path, value))
    assert (error.where, error.reason) == (where, "bad_value")


@pytest.mark.parametrize("path, where", HOMES, ids=[w for _, w in HOMES])
def test_a_missing_source_is_missing_field_at_the_source(path: tuple[str | int, ...], where: str) -> None:
    error = refused(put(data(), path, GONE))
    assert (error.where, error.reason) == (where, "missing_field")


@pytest.mark.parametrize("path, where", HOMES, ids=[w for _, w in HOMES])
@pytest.mark.parametrize("value", [None, 3, True, ["bible"]])
def test_a_source_that_is_not_a_string_is_bad_type(path: tuple[str | int, ...], where: str, value: object) -> None:
    error = refused(put(data(), path, value))
    assert (error.where, error.reason) == (where, "bad_type")


def test_the_source_is_kept_on_the_parsed_entry() -> None:
    d = data()
    put(d, ("scenes", 0, "source"), "bible")
    put(d, ("days", "played", 0, "source"), "draft")
    put(d, ("days", "unplaced", 0, "source"), "design")
    c = content(d)
    assert (c.scenes[0].source, c.days.played[0].source, c.days.unplaced[0].source) == ("bible", "draft", "design")


def test_cues_are_a_field_on_the_span_and_only_yawn_is_one() -> None:
    d = put(data(), ("lines", 1, "text"), GONE)
    put(d, ("lines", 1, "spans"), [{"text": "a", "cue": "yawn"}, {"text": "b"}])
    assert [s.cue for s in content(d).lines[1].spans] == ["yawn", None]
    put(d, ("lines", 1, "spans", 1, "cue"), "sneeze")
    error = refused(d)
    assert (error.where, error.reason) == ("lines[1].spans[1].cue", "bad_value")
