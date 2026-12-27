"""Behaviour keys on fields, never on words: rewording every prose string changes no problem and no parsed field."""
import dataclasses
from collections.abc import Mapping
from typing import Any

import pytest

from gotobeds_app.engine import Content
from tests.content_contract.build import Data, content, data, line, listing, put, span

PROSE_KEYS = {"name", "text", "ends"}
def is_dict(node: Any) -> bool:
    return isinstance(node, dict)


def is_list(node: Any) -> bool:
    return isinstance(node, list)


def dict_items(value: Any) -> list[tuple[Any, Any]]:
    return list(value.items())


def reword(node: Any) -> Any:
    if is_dict(node):
        return {k: ("shop yawn guided: bible, real_problem" if k in PROSE_KEYS and isinstance(v, str) else reword(v))
                for k, v in node.items()}
    if is_list(node):
        return [reword(x) for x in node]
    return node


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
        return {k: strip(v) for k, v in dict_items(value)}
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
