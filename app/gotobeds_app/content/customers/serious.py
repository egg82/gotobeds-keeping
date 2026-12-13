"""Serious cases (docs/decisions/counter.md, "A serious case let down is echoed by its ailment"): a case marked `serious`
is one a pool visit comes with, since only a pool visit let down is echoed.

- `not_pool` at `cases.<case id>.serious` for a serious case no pool visit has."""

from collections.abc import Iterator, Mapping

from ...engine import Content
from ...minigames.diagnosis import Case
from ..problem import Problem


def check_serious(content: Content, cases: Mapping[str, Case], serious: frozenset[str]) -> Iterator[Problem]:
    pool = content.customers
    pooled = {content.visit_by_id[v].case for v in (pool.visits if pool is not None else ())}
    for case in sorted(serious):
        if case in cases and case not in pooled:
            yield Problem(f"cases.{case}.serious", "not_pool")
