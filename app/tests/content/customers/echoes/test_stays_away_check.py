"""A villager of the pool is never kept away for good (`content/customers/stays_away.py`): every promise of theirs that
can break has an answering scene placed after its last possible break, and none mends by a late call-back."""
from dataclasses import replace

from gotobeds_app.content.customers.stays_away import check_stays_away
from gotobeds_app.engine import Content, Customers
from gotobeds_app.services import shipped

C = shipped().content


def _pool() -> Customers:
    assert C.customers is not None
    return C.customers

VISIT = "hob_forget"


def _reasons(content: Content) -> list[tuple[str, str, tuple[str, ...]]]:
    return [(p.where, p.reason, p.detail) for p in check_stays_away(content)]


def _visit_with(content: Content, **changes: object) -> Content:
    return replace(content, visits=tuple(replace(v, **changes) if v.id == VISIT else v for v in content.visits))


def test_the_shipped_promises_of_pool_villagers_all_have_an_answer() -> None:
    pool = {C.visit_by_id[v].villager for v in _pool().visits}
    promises = [v.id for v in C.visits if v.id not in _pool().visits and v.villager in pool
                and any(r.owes_work for r in v.on_outcome.values())]
    assert VISIT in promises and len(promises) >= 5
    assert _reasons(C) == []


def test_a_promise_with_no_answering_scene_is_refused() -> None:
    answers = {s.id for s in C.scenes if s.id.startswith("echo_hob_forget")}
    assert answers
    bare = replace(C, scenes=tuple(s for s in C.scenes if s.id not in answers))
    assert _reasons(bare) == [(f"visits[{next(i for i, v in enumerate(C.visits) if v.id == VISIT)}]", "no_answer", ("hob_forget_owed",))]


def test_an_answer_placed_before_the_last_possible_break_is_refused() -> None:
    late = _visit_with(C, due_in_days=40)
    assert [r for _, r, _ in _reasons(late)] == ["no_answer"]


def test_a_reply_that_stays_for_a_late_call_back_is_refused() -> None:
    reply = C.visit_by_id[VISIT].on_outcome["hob_forget_owed"]
    stays = _visit_with(C, on_outcome={**C.visit_by_id[VISIT].on_outcome, "hob_forget_owed": replace(reply, stays_until=300)})
    assert [r for _, r, _ in _reasons(stays)] == ["no_answer"]
