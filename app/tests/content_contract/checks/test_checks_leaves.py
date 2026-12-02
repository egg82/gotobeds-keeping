"""A visit's `leaves` (its exit line by how it ended) and a scene's `leaves` (the cast's exit): parsed, heard through the
entry, and checked like any other line reference."""
from tests.content_contract.build import Data, content, data, line, listing, put
from tests.content_contract.test_format import refused


def with_exits() -> Data:
    d = data()
    d["lines"] += [line("ann_out", "shop", "Ann goes."), line("dusk_out", "shop", "They go.")]
    put(d, ("visits", 0, "leaves"), {"served": "ann_out", "left": "ann_out"})
    put(d, ("scenes", 0, "leaves"), "dusk_out")
    return d


def test_exits_parse_by_how_the_visit_ended_and_are_heard() -> None:
    c = content(with_exits())
    assert dict(c.visits[0].leaves) == {"served": "ann_out", "left": "ann_out"} and "ann_out" in c.visits[0].lines
    assert c.scenes[0].leaves == "dusk_out" and dict(c.visits[1].leaves) == {} and c.scenes[0].lines == ("scene_line", "shop_says")
    assert listing(with_exits()) == []


def test_an_unknown_ending_or_an_empty_set_is_refused() -> None:
    error = refused(put(with_exits(), ("visits", 0, "leaves"), {"vanished": "ann_out"}))
    assert (error.where, error.reason) == ("visits[0].leaves.vanished", "bad_value")
    assert refused(put(with_exits(), ("visits", 0, "leaves"), {})).where == "visits[0].leaves"


def test_an_exit_naming_no_line_is_unknown() -> None:
    d = put(put(with_exits(), ("visits", 0, "leaves", "left"), "nope"), ("scenes", 0, "leaves"), "gone")
    found = [(w, r) for w, r, _ in listing(d)]
    assert ("visits[0].leaves.left", "unknown_id") in found and ("scenes[0].leaves", "unknown_id") in found
