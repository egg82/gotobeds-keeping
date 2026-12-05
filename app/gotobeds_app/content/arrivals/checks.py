"""The checks on villagers' arrivals (docs/decisions/presentation.md, "Lines carry the scene in full sentences, and
every name is introduced"): an arrival names lines that exist, and greets in the villager's own voice. That everyone who
comes to the counter has one is the simulator's (`sim/showings.py`), which sees who is met where."""

from collections.abc import Iterator

from ...engine import Content
from ..problem import Problem


def check_arrivals(content: Content) -> Iterator[Problem]:
    """`unknown_id` at `villagers[i].arrival[j]` for no line; `arrival_unvoiced` at `villagers[i].arrival` for an arrival
    none of whose lines they speak."""
    lines = {x.id: x for x in content.lines}
    for i, v in enumerate(content.villagers):
        yield from (Problem(f"villagers[{i}].arrival[{j}]", "unknown_id") for j, x in enumerate(v.arrival) if x not in lines)
        if v.arrival and all(x in lines and lines[x].speaker != v.id for x in v.arrival):
            yield Problem(f"villagers[{i}].arrival", "arrival_unvoiced")
