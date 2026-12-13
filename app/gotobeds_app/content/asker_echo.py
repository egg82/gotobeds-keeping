"""Every outcome an ask visit records for its asker has a reaction (#973): `check_asker_echoes`."""

from collections.abc import Iterator, Mapping
from dataclasses import replace

from ..engine import Content, Visit
from ..minigames import forget, ring
from .callings import BottleCalling
from .problem import Problem
from .unthreadings import Unthreading
from .when_checks import outcomes_of


def _keys(entry: object, visit: Visit, outcome: str) -> bool:
    when = getattr(entry, "when", None)
    return when is not None and any(c.beat == visit.id and outcome in c.states for c in when.conditions)


def check_asker_echoes(content: Content, threadings: Mapping[str, ring.Case], unthreadings: Mapping[str, Unthreading],
                       callings: Mapping[str, BottleCalling], forgettings: Mapping[str, forget.Case]) -> Iterator[Problem]:
    """`no_asker_echo` at `visits[i].on_outcome.<pick>` (detail: the outcome) for each outcome an ask visit records when a pick
    meets the request, with no `echo` scene whose `when` is that visit standing in the outcome and whose cast has the asker, unless
    the visit's `reaction` names a visit or scene keyed the same way; `unknown_id` at `visits[i].reaction` for a name that is
    neither, and `reaction_not_keyed` there (detail: the outcome) for one that does not stand in an outcome it must carry."""
    beats = {e.id: e for e in (*content.visits, *content.scenes)}
    echoes = [s for s in content.scenes if s.echo]
    for i, v in enumerate(content.visits):
        if v.kind != "ask":
            continue
        named = beats.get(v.reaction) if v.reaction is not None else None
        if v.reaction is not None and named is None:
            yield Problem(f"visits[{i}].reaction", "unknown_id")
        for key, reply in v.on_outcome.items():
            if reply.meets != "request":
                continue
            for outcome in sorted(outcomes_of(content, threadings, unthreadings, replace(v, on_outcome={key: reply}), callings, forgettings)):
                if any(_keys(s, v, outcome) and v.villager in s.cast for s in echoes):
                    continue
                if named is not None and not _keys(named, v, outcome):
                    yield Problem(f"visits[{i}].reaction", "reaction_not_keyed", (outcome,))
                elif named is None:
                    yield Problem(f"visits[{i}].on_outcome.{key}", "no_asker_echo", (outcome,))
