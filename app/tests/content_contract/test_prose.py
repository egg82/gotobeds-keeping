"""Behaviour keys on fields, never on words: rewording every prose string, or renaming every id to a word the format
uses, changes no problem and no parsed field."""
import dataclasses
from collections.abc import Mapping
from typing import Any, cast

import pytest

from gotobeds_app.engine import Content
from tests.content_contract.build import Data, content, data, line, listing, put, span

PROSE_KEYS = {"name", "text", "ends"}
DECOYS = ["yawn", "trade", "diagnosis", "glad", "neutral", "worried", "sheepish", "cross", "bible", "design", "draft",
          "guided", "real_problem", "request", "neither", "patron", "regular", "herb_bed", "forage", "event", "feature",
          "condition", "remedy", "morning", "afternoon", "night", "spans", "text", "points_at", "cue", "kept", "opening",
          "offers", "wants", "cast", "played", "unplaced"]
CALENDAR_IDS = {"carter", "market", "shop"}


def reword(node: Any) -> Any:
    if isinstance(node, dict):
        fields = cast(dict[str, Any], node)
        return {k: ("shop yawn guided: bible, real_problem" if k in PROSE_KEYS and isinstance(v, str) else reword(v))
                for k, v in fields.items()}
    if isinstance(node, list):
        items = cast(list[Any], node)
        return [reword(x) for x in items]
    return node


def ids_in(node: Any, found: list[str]) -> None:
    if isinstance(node, dict):
        fields = cast(dict[str, Any], node)
        for k, v in fields.items():
            if k in ("id", "outcome") and isinstance(v, str) and v not in found and v not in CALENDAR_IDS:
                found.append(v)
            ids_in(v, found)
    elif isinstance(node, list):
        items = cast(list[Any], node)
        for x in items:
            ids_in(x, found)


def rename(node: Any, mapping: dict[str, str]) -> Any:
    if isinstance(node, dict):
        fields = cast(dict[str, Any], node)
        return {mapping.get(k, k): rename(v, mapping) for k, v in fields.items()}
    if isinstance(node, list):
        items = cast(list[Any], node)
        return [rename(x, mapping) for x in items]
    return mapping.get(node, node) if isinstance(node, str) else node


def decoy_ids(d: Data) -> Data:
    ids: list[str] = []
    ids_in(d, ids)
    assert len(ids) <= len(DECOYS)
    return rename(d, dict(zip(ids, DECOYS)))


def faulty() -> list[Data]:
    out: list[Data] = []
    d = data(); put(d, ("lines", 5, "speaker"), "ann"); out.append(d)
    d = data(); del d["visits"][0]["on_outcome"]["o_tea"]; out.append(d)
    d = data(); d["lines"].append(line("spare", "ann", "x")); out.append(d)
    d = data(); put(d, ("lines", 0, "spans", 3, "points_at", 0, "id"), "nope"); out.append(d)
    d = data(); put(d, ("lines", 0), line("ann_ask", "ann", "x")); out.append(d)
    d = data(); d["days"]["unplaced"] = []; out.append(d)
    d = data(); d["days"]["played"][0]["night"].append("dusk"); out.append(d)
    d = data(); put(d, ("ingredients", 0, "from"), [{"kind": "herb_bed"}]); out.append(d)
    d = data(); d["lines"].append(line("loose", "ann", spans=[span("x", ("feature", "f_pale"))])); out.append(d)
    return out


def strip(value: Any) -> Any:
    """`value` as plain lists and dicts, without the prose fields."""
    if dataclasses.is_dataclass(value) and not isinstance(value, type):
        return {f.name: strip(getattr(value, f.name)) for f in dataclasses.fields(value) if f.name != "name"}
    if isinstance(value, (tuple, list)):
        seq: list[Any] = [*value]
        return [strip(v) for v in seq]
    if isinstance(value, Mapping):
        pairs = cast(Mapping[Any, Any], value)
        return {k: strip(v) for k, v in pairs.items()}
    return value


def shape(c: Content) -> Any:
    """Every parsed field except the prose ones."""
    out = strip(c)
    for ln in out["lines"]:
        for sp in ln["spans"]:
            del sp["text"]
    return out


@pytest.mark.parametrize("d", [data()] + faulty(), ids=lambda d: str(len(listing(d))))
def test_rewording_all_prose_changes_no_problem(d: Data) -> None:
    assert listing(reword(d)) == listing(d)


def test_rewording_all_prose_changes_no_parsed_field_but_the_prose() -> None:
    assert shape(content(reword(data()))) == shape(content(data()))
    assert content(reword(data())).lines[1].text == "shop yawn guided: bible, real_problem"


@pytest.mark.parametrize("d", [data()] + faulty(), ids=lambda d: str(len(listing(d))))
def test_renaming_every_id_to_a_word_the_format_uses_changes_no_problem_reason(d: Data) -> None:
    assert [r for _, r, _ in listing(decoy_ids(d))] == [r for _, r, _ in listing(d)]


def test_the_renamed_set_parses_to_the_same_shape_under_other_names() -> None:
    renamed = content(decoy_ids(data()))
    base = content(data())
    assert [v.role for v in renamed.villagers] == [v.role for v in base.villagers]
    assert [(v.kind, v.guided, v.due_in_days) for v in renamed.visits] == [(v.kind, v.guided, v.due_in_days)
                                                                             for v in base.visits]
    assert [[s.cue for s in ln.spans] for ln in renamed.lines] == [[s.cue for s in ln.spans] for ln in base.lines]
    assert [r.meets for r in renamed.visits[0].on_outcome.values()] == [r.meets for r in base.visits[0].on_outcome.values()]
