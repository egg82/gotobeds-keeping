"""One remedy has one nature in the pool (docs/decisions/trade.md, "Pool remedies come from Ebba's shelf, not the routes"): a remedy a visit
wins with from Ebba's shelf is not owed made by another, since the case foot would say both."""
from dataclasses import replace

from gotobeds_app.content import check_content
from gotobeds_app.engine import Content
from gotobeds_app.services import shipped

LIB = shipped()


def _natures(content: Content) -> list[tuple[str, tuple[str, ...]]]:
    return [(p.where, p.detail) for p in check_content(content, LIB.calendar, LIB.cases) if p.reason == "two_natures"]


def _owed_winner(content: Content) -> tuple[str, str]:
    """A pool visit and the outcome it owes a made remedy for."""
    pool = {c.visit for c in content.customers.pool} if content.customers is not None else set[str]()
    return next((v.id, k) for v in content.visits if v.id in pool for k, r in v.on_outcome.items() if r.hands_over is not None)


def _without_hands_over(content: Content, visit: str, outcome: str) -> Content:
    swapped = tuple(replace(v, on_outcome={**v.on_outcome, outcome: replace(v.on_outcome[outcome], hands_over=None)})
                    if v.id == visit else v for v in content.visits)
    return replace(content, visits=swapped)


def test_the_shipped_pool_wins_with_each_remedy_one_way() -> None:
    assert _natures(LIB.content) == []


def test_a_made_remedy_won_with_from_the_shelf_in_one_entry_is_two_natures() -> None:
    visit, outcome = _owed_winner(LIB.content)
    planted = _without_hands_over(LIB.content, visit, outcome)
    index = next(i for i, c in enumerate(LIB.content.customers.pool) if c.visit == visit) if LIB.content.customers is not None else -1
    found = _natures(planted)
    assert [w for w, _ in found] == [f"customers.pool[{index}].visit"] and len(found[0][1]) == 1, "control: one shelf entry among the owed"
