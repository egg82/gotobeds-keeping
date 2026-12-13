"""Every outcome an ask visit records for night work its asker was promised has a reaction (#973): `check_asker_echoes`."""

from collections.abc import Iterator, Mapping
from dataclasses import replace

from ...engine import Content
from ...minigames import forget, ring
from ..callings import BottleCalling
from ..problem import Problem
from ..unthreadings import Unthreading
from ..when_checks import outcomes_of


def _keys(entry: object, visit: str, outcome: str) -> bool:
    when = getattr(entry, "when", None)
    return when is not None and any(c.beat == visit and outcome in c.states for c in when.conditions)


def check_asker_echoes(content: Content, threadings: Mapping[str, ring.Case], unthreadings: Mapping[str, Unthreading],
                       callings: Mapping[str, BottleCalling], forgettings: Mapping[str, forget.Case]) -> Iterator[Problem]:
    """`no_asker_echo` at `visits[i].on_outcome.<pick>` (detail: the outcome) for each outcome an ask visit records when a pick
    meets the request and owes night work (a threading, releasing, calling back or forgetting; a daylight errand is no night's
    work), with no `echo` scene whose `when` has that visit standing in the outcome,
    unless the visit's `reaction` names visits or scenes for that outcome; `unknown_id` at `visits[i].reaction.<outcome>` for a
    name that is neither, and `reaction_not_keyed` there for each one whose `when` does not have the visit in that outcome."""
    beats = {e.id: e for e in (*content.visits, *content.scenes)}
    echoes = [s for s in content.scenes if s.echo]
    for i, v in enumerate(content.visits):
        if v.kind != "ask":
            continue
        for key, reply in v.on_outcome.items():
            if reply.meets != "request" or not reply.at_night:
                continue
            for outcome in sorted(outcomes_of(content, threadings, unthreadings, replace(v, on_outcome={key: reply}), callings, forgettings)):
                if any(_keys(s, v.id, outcome) for s in echoes):
                    continue
                named = v.reaction.get(outcome, ())
                if not named:
                    yield Problem(f"visits[{i}].on_outcome.{key}", "no_asker_echo", (outcome,))
                for name in named:
                    if name not in beats:
                        yield Problem(f"visits[{i}].reaction.{outcome}", "unknown_id")
                    elif not _keys(beats[name], v.id, outcome):
                        yield Problem(f"visits[{i}].reaction.{outcome}", "reaction_not_keyed")
