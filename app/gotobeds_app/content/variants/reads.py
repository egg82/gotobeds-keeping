"""What a base scene reads (`Content.reads`, `engine.read_when`): its own `when`, with each beat its variants key
narrowed to the states that beat can stand in (`when_checks.beat_states`) that no variant names. The states run
declined, left, none, unmet first, then by name, so the first is the plainest "otherwise" a branch run can aim at."""

from collections.abc import Mapping
from dataclasses import replace
from types import MappingProxyType

from ...engine import DECLINED, Content, Scene, When
from ...minigames import forget, ring
from ..callings import BottleCalling
from ..unthreadings import Unthreading
from ..when_checks import NO_FORGETTINGS, beat_states

FIRST = (DECLINED, "left", "none", "unmet")


def _ordered(states: set[str]) -> tuple[str, ...]:
    return (*(s for s in FIRST if s in states), *sorted(states - set(FIRST)))


def beats_of(when: When | None) -> dict[str, set[str]]:
    """Each beat `when` keys, with the states it names of it."""
    out: dict[str, set[str]] = {}
    for c in (when.conditions if when is not None else ()):
        if c.beat is not None:
            out.setdefault(c.beat, set()).update(c.states)
    return out


def shared(base: When | None, variants: list[When | None]) -> set[str]:
    """The beats `base` and every variant key with exactly the same states: a variant adds nothing to them."""
    own = beats_of(base)
    named = [beats_of(v) for v in variants]
    return {b for b, states in own.items() if named and all(n.get(b) == states for n in named)}


def keyed(content: Content, base: Scene) -> dict[str, set[str]]:
    """Each beat `base`'s variants key and do not share with it, with the states they name of it."""
    whens = [s.when for v in base.variants if (s := content.scene_by_id.get(v)) is not None]
    out: dict[str, set[str]] = {}
    for w in whens:
        for beat, states in beats_of(w).items():
            out.setdefault(beat, set()).update(states)
    return {b: states for b, states in out.items() if b not in shared(base.when, whens)}


def with_reads(content: Content, threadings: Mapping[str, ring.Case], unthreadings: Mapping[str, Unthreading],
               callings: Mapping[str, BottleCalling], forgettings: Mapping[str, forget.Case] = NO_FORGETTINGS) -> Content:
    """`content` with `reads` set for every base whose variants key a beat."""
    reads: dict[str, When] = {}
    for base in content.scenes:
        own = list(base.when.conditions) if base.when is not None else []
        for beat in shared(base.when, [s.when for v in base.variants if (s := content.scene_by_id.get(v)) is not None]):
            at = next(i for i, c in enumerate(own) if c.beat == beat)
            own[at] = replace(own[at], states=_ordered(beat_states(content, threadings, unthreadings, beat, callings, forgettings)
                                                       & set(own[at].states)))
        for beat, named in keyed(content, base).items():
            rest = beat_states(content, threadings, unthreadings, beat, callings, forgettings) - named
            at = next((i for i, c in enumerate(own) if c.beat == beat), None)
            if at is None:
                own.append(When(beat, _ordered(rest)))
            else:
                own[at] = replace(own[at], states=_ordered(rest & set(own[at].states)))
        if own and base.variants:
            reads[base.id] = replace(own[0], also=tuple(own[1:]))
    return replace(content, reads=MappingProxyType(reads)) if reads else content
