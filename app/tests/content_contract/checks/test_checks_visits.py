"""Check 3, visits: the replies a diagnosis visit must have, the pieces its request lines point at, guidance, and who
may offer a trade visit's ingredients."""
from typing import Any

import pytest

from tests.content_contract.build import Data, data, line, listing, put, span

OPEN = ("visits[0].request", "grid_open", ("c_tired", "c_low", "c_sleepless"))
"""A request with no linked line leaves the grid unreadable (`content/customers/grids.py`)."""


def outcomes(d: Data) -> dict[str, Any]:
    return d["visits"][0]["on_outcome"]


def test_an_outcome_of_the_case_with_no_reply_is_missing_outcome_with_its_id_in_detail() -> None:
    d = data()
    del outcomes(d)["o_tonic"]
    assert ("visits[0].on_outcome", "missing_outcome", ("o_tonic",)) in listing(d)


def test_an_entry_no_remedy_of_the_case_has_is_unknown_outcome_at_its_key() -> None:
    d = data()
    outcomes(d)["o_nonsense"] = {"meets": "neither", "line": "ann_cordial"}
    assert listing(d) == [("visits[0].on_outcome.o_nonsense", "unknown_outcome", ())]


def test_the_outcome_checks_are_skipped_when_the_visits_case_does_not_exist() -> None:
    d = put(data(), ("visits", 0, "case"), "no_case")
    del outcomes(d)["o_tea"]
    outcomes(d)["o_nonsense"] = {"meets": "neither", "line": "ann_cordial"}
    got = listing(d)
    assert ("visits[0].case", "unknown_id", ()) in got
    assert not any(r in ("missing_outcome", "unknown_outcome") for _, r, _ in got)


@pytest.mark.parametrize("path, kind, name", [
    (("lines", 0, "spans", 1, "points_at", 0), "condition", "c_nope"),
    (("lines", 0, "spans", 3, "points_at", 0), "feature", "f_nope"),
    (("lines", 0, "spans", 4, "points_at", 0), "remedy", "r_nope"),
])
def test_a_piece_not_in_the_visits_case_is_unknown_id_at_its_exact_path(path: Any, kind: str, name: str) -> None:
    d = put(data(), path, {"kind": kind, "id": name})
    span_i, piece_i = path[3], path[5]
    assert listing(d) == [(f"visits[0].request[0]:ann_ask.spans[{span_i}].points_at[{piece_i}]", "unknown_id", ())]


@pytest.mark.parametrize("kind, ident", [("condition", "f_pale"), ("feature", "c_tired"), ("remedy", "o_tea"),
                                         ("feature", "r_tea"), ("condition", "r_tea")])
def test_a_pieces_id_is_checked_within_its_own_kind(kind: str, ident: str) -> None:
    d = put(data(), ("lines", 0, "spans", 3, "points_at", 0), {"kind": kind, "id": ident})
    assert [(r) for _, r, _ in listing(d)] == ["unknown_id"]


def test_a_guided_visit_whose_request_has_no_linked_line_is_guided_without_links_at_the_request() -> None:
    d = data()
    put(d, ("lines", 0), line("ann_ask", "ann", "Something for her."))
    assert listing(d) == [("visits[0].request", "guided_without_links", ()), OPEN]


def test_one_linked_request_line_is_enough_for_a_guided_visit() -> None:
    d = data()
    put(d, ("visits", 0, "request"), ["ann_plain", "ann_ask"])
    assert listing(d) == []


def test_an_unguided_visit_needs_no_links() -> None:
    d = data()
    put(d, ("lines", 0), line("ann_ask", "ann", "Something for her."))
    put(d, ("visits", 0, "guided"), False)
    assert listing(d) == [OPEN]


def test_links_in_an_opening_do_not_make_a_guided_visit_guided() -> None:
    d = data()
    put(d, ("lines", 0), line("ann_ask", "ann", "Something for her."))
    d["lines"].append(line("linked_open", "ann", spans=[span("x", ("feature", "f_pale"))]))
    put(d, ("visits", 0, "opening"), ["linked_open"])
    got = listing(d)
    assert ("visits[0].request", "guided_without_links", ()) in got
    assert ("lines[8]", "links_outside_request", ()) in got


@pytest.mark.parametrize("supplies", [
    [{"kind": "herb_bed"}],
    [{"kind": "forage", "villager": "bo"}],
    [{"kind": "trade", "villager": "ann"}],
    [{"kind": "event", "event": "carter"}],
])
def test_an_offer_without_a_trade_supply_naming_the_visits_villager_is_not_offered_by(supplies: list[Data]) -> None:
    d = put(data(), ("ingredients", 0, "from"), supplies)
    assert listing(d) == [("visits[1].offers[0]", "not_offered_by", ())]


def test_the_matching_trade_supply_may_be_any_of_several() -> None:
    d = put(data(), ("ingredients", 0, "from"),
            [{"kind": "herb_bed"}, {"kind": "trade", "villager": "ann"}, {"kind": "trade", "villager": "bo"}])
    assert listing(d) == []
