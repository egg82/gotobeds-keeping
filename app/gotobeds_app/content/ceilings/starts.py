"""A releasing's live charms (`unthread_checks.live_charms`) at each start the content check walks it from, for the size
plan: every start the ring's earlier cases can leave that a visit owing it can come at (`unthread_checks.needs`). A
case's own row counts its start with every earlier case on the ring released (an alternative's, every case before its
group); any other start is counted under its settled subjects."""

from collections.abc import Mapping

from ...engine import Content
from ..unthread_checks import alternatives, live_charms, needs, owing_order, walk_starts
from ..unthreadings import Unthreading

type Counts = dict[tuple[str, ...], int]
"""Settled subject ids, in subject order, to the most live charms over the starts with them settled."""


def met_counts(content: Content, unthreadings: Mapping[str, Unthreading]) -> dict[str, tuple[tuple[str, ...], Counts]]:
    """Each case: the settled subjects of its start with every earlier case on its ring released, and its `Counts`."""
    order, together = owing_order(content, unthreadings), alternatives(content, unthreadings)
    out: dict[str, tuple[tuple[str, ...], Counts]] = {}
    for ring in dict.fromkeys(unthreadings[c].ring for c in order):
        cases = [c for c in order if unthreadings[c].ring == ring]
        done: set[str] = set()
        before, group = set[str](), frozenset[str]()
        for case_id in cases:
            if case_id not in group:
                before, group = set(done), together.get(case_id, frozenset({case_id}))
            case = unthreadings[case_id].case
            out[case_id] = (tuple(s.id for s in case.subjects if s.id in before), {})
            done |= set(case.frees)
        owed = needs(content, {c: unthreadings[c] for c in cases})
        for case_id, start, _ in walk_starts(cases, unthreadings, owed, together):
            counts = out[case_id][1]
            counts[start[1]] = max(counts.get(start[1], 0), live_charms(unthreadings[case_id].case, start))
    return out
