"""The `rumours` content kind: its format, and the checks that reach it (its line exists and is heard through it)."""
import pytest

from tests.content_contract.build import Data, data, line, listing, put
from tests.content_contract.test_format import refused


def rumoured() -> Data:
    d = data()
    d["lines"].append(line("bo_heard", "bo", "Fog's lifting."))
    d["rumours"] = [{"id": "fog", "day": 4, "line": "bo_heard", "icon": "fish", "source": "draft"}]
    return d


@pytest.mark.parametrize(("path", "value", "where", "reason"), [
    (("rumours", 0, "day"), 0, "rumours[0].day", "bad_value"),
    (("rumours", 0, "line"), "", "rumours[0].line", "bad_type"),
    (("rumours", 0, "when"), "soon", "rumours[0].when", "unknown_field"),
])
def test_a_malformed_rumour_is_refused_where_it_is_wrong(path: tuple[str | int, ...], value: object, where: str, reason: str) -> None:
    error = refused(put(rumoured(), path, value))
    assert (error.where, error.reason) == (where, reason)


def test_a_repeated_rumour_id_is_a_duplicate() -> None:
    d = rumoured()
    d["rumours"].append(dict(d["rumours"][0]))
    error = refused(d)
    assert (error.where, error.reason) == ("rumours[1].id", "duplicate_id")


def test_a_rumour_naming_no_line_is_unknown_and_its_line_otherwise_unused() -> None:
    d = put(rumoured(), ("rumours", 0, "line"), "nothing")
    assert listing(d) == [("rumours[0].line", "unknown_id", ()), ("lines[8]", "unused_line", ())]
