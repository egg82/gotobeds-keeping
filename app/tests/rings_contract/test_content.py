"""Rings and holders in content: a ring names who holds it, at least one villager; a reply's `lets_go` names a ring its
visit's villager holds, and never sits beside night work; beside `hands_over` the let-go comes at the hand-over."""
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


def test_a_ring_parses_with_its_holders_and_a_reply_with_what_it_lets_go() -> None:
    c = content(with_ring(("ann", "bo"), lets_go="rg"))
    assert c.rings[0].holders == ("ann", "bo")
    assert next(v for v in c.visits if v.id == "ann_visit").on_outcome["o_tonic"].lets_go == "rg"
    assert listing(with_ring(("ann", "bo"), lets_go="rg")) == []


@pytest.mark.parametrize("holders", [[], "ann", None, [1]])
def test_a_ring_without_holders_is_refused(holders: Any) -> None:
    d = with_ring()
    if holders is None:
        del d["rings"][0]["holders"]
    else:
        d["rings"][0]["holders"] = holders
    with pytest.raises(ContentFormatError) as error:
        content(d)
    assert error.value.where.startswith("rings[0]")


def test_a_ring_names_its_subject_for_prose_and_its_short_label_for_the_strip() -> None:
    ring = content(with_ring()).rings[0]
    assert (ring.subject, ring.strip) == ("Ann's keeping", "Ann")


@pytest.mark.parametrize("field", ["subject", "strip"])
def test_a_ring_without_its_subject_or_strip_is_refused(field: str) -> None:
    d = with_ring()
    del d["rings"][0][field]
    with pytest.raises(ContentFormatError) as error:
        content(d)
    assert error.value.where.startswith("rings[0]")


def test_lets_go_beside_night_work_is_refused_and_beside_a_hand_over_or_a_forgetting_parses() -> None:
    for extra in ({"works": "rg", "asker": "ann"}, {"releases": "x"}, {"calls": "x"}):
        d = with_ring(lets_go="rg")
        entry(d, "visits", "ann_visit")["on_outcome"]["o_tonic"] |= extra
        with pytest.raises(ContentFormatError) as error:
            content(d)
        assert error.value.reason == "conflicting_fields"
    visits = content(with_ring(lets_go="rg", hands_over="tonic")).visits
    reply = next(v for v in visits if v.id == "ann_visit").on_outcome["o_tonic"]
    assert (reply.hands_over, reply.lets_go) == ("tonic", "rg")
    d = with_ring(lets_go="rg", forgets="x")
    forgetting = next(v for v in content(d).visits if v.id == "ann_visit").on_outcome["o_tonic"]
    assert (forgetting.forgets, forgetting.lets_go) == ("x", "rg")


def test_holders_and_lets_go_must_resolve() -> None:
    assert ("rings[0].holders[1]", "unknown_id", ()) in listing(with_ring(("ann", "nobody")))
    where = "visits[0].on_outcome.o_tonic.lets_go"
    assert (where, "unknown_id", ()) in listing(with_ring(lets_go="nope"))
    assert (where, "not_a_holder", ()) in listing(with_ring(("bo",), lets_go="rg"))
