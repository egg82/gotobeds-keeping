"""Rings and holders in content: a ring names who holds it, at least one villager; a reply's `lets_go` names a ring its
visit's villager holds, and never sits beside night work."""
from typing import Any

import pytest

from gotobeds_app.engine import ContentFormatError
from tests.content_contract.build import content, data, entry, listing


def with_ring(holders: tuple[str, ...] = ("ann",), **reply: Any) -> dict[str, Any]:
    d = data()
    d["rings"] = [{"id": "rg", "name": "Ann's keeping", "subject": "Ann's keeping", "strip": "Ann", "villager": "ann", "kept": None, "threading": "ring_a", "due": "09-29",
                   "holders": list(holders), "source": "draft"}]
    entry(d, "visits", "ann_visit")["on_outcome"]["o_tonic"] |= reply
    return d


@pytest.mark.parametrize("holders", [[], "ann"])
def test_a_ring_without_holders_is_refused(holders: Any) -> None:
    d = with_ring()
    d["rings"][0]["holders"] = holders
    with pytest.raises(ContentFormatError) as error:
        content(d)
    assert error.value.where.startswith("rings[0]")


def test_lets_go_beside_night_work_is_refused() -> None:
    for extra in ({"works": "rg", "asker": "ann"}, {"releases": "x"}, {"calls": "x"}):
        d = with_ring(lets_go="rg")
        entry(d, "visits", "ann_visit")["on_outcome"]["o_tonic"] |= extra
        with pytest.raises(ContentFormatError) as error:
            content(d)
        assert error.value.reason == "conflicting_fields"


def test_holders_and_lets_go_must_resolve() -> None:
    assert ("rings[0].holders[1]", "unknown_id", ()) in listing(with_ring(("ann", "nobody")))
    where = "visits[0].on_outcome.o_tonic.lets_go"
    assert (where, "unknown_id", ()) in listing(with_ring(lets_go="nope"))
    assert (where, "not_a_holder", ()) in listing(with_ring(("bo",), lets_go="rg"))
