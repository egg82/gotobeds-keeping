"""Amos teaches the book row in green (#770): his three green aches each have a case of his own whose third row,
"They've brought it to you before", names his family and is answered from the grimoire, and his ledger line points at
it. The row says nothing in the table (every condition takes it either way), so the record is all it adds; harvest keeps
the shared tables."""
import pytest

from gotobeds_app.minigames.diagnosis import check_case
from gotobeds_app.services import shipped

LIB = shipped()
BY_ID = LIB.world().content.visit_by_id
LINES = {line.id: line for line in LIB.content.lines}
ACHES = ("rheumatism", "stiff", "sprain")


@pytest.mark.parametrize("ache", ACHES)
def test_amos_green_ache_has_his_own_case_whose_book_row_names_his_family(ache: str) -> None:
    visit = BY_ID[f"amos_ache_{ache}_green"]
    case, shared = LIB.cases[visit.case or ""], LIB.cases[f"ache_{ache}_green"]
    assert case.id == visit.id and check_case(case).ok
    *kept, book = case.features
    assert [f.id for f in kept] == [f.id for f in shared.features][:2]
    assert (book.id, book.family, case.truth[book.id]) == ("brought_before", visit.request[0], "yes")
    assert {c.has[book.id] for c in case.conditions} == {"either"}
    assert visit.request[2] == f"amos_ache_{ache}_book"
    points = {(p.kind, p.id) for span in LINES[visit.request[2]].spans for p in span.points_at}
    assert points == {("feature", "brought_before")}


def test_no_one_else_and_no_harvest_table_carries_a_book_row() -> None:
    carriers = sorted(c.id for c in LIB.cases.values() if any(f.family is not None for f in c.features))
    assert carriers == sorted(f"amos_ache_{a}_green" for a in ACHES)
    assert all(BY_ID[f"amos_ache_{a}_harvest"].case == f"ache_{a}_harvest" for a in ACHES)
