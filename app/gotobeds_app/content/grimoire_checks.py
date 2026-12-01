"""The checks on the grimoire: ingredients' tags, and each entry's page, `learned` and `closes` (the reasons and their
`where` paths: `content/__init__.py`)."""

from collections.abc import Iterator, Mapping

from ..engine import HOLD_BANDS, Content, Entry, Made, Slot, State, Used, When, band
from ..minigames import ring
from .unthreadings import Unthreading
from .problem import Problem
from .when_checks import beat_states, hold_when, trust_when

_Cases = tuple[Mapping[str, ring.Case], Mapping[str, Unthreading]]
"""The threading and unthreading cases a beat's outcomes come from (`when_checks.beat_states`)."""
_START = State(seed=0, day=1, slot=Slot.MORNING, hours_left=0, turn=0)


def check_grimoire(content: Content, threadings: Mapping[str, ring.Case],
                   unthreadings: Mapping[str, Unthreading]) -> tuple[Problem, ...]:
    """Every problem with the grimoire: ingredients' tags first, then each entry in data order."""
    return (*_tags(content), *(p for i, e in enumerate(content.grimoire.entries)
                               for p in _entry(content, (threadings, unthreadings), f"grimoire.entries[{i}]", i, e)))


def _tags(content: Content) -> Iterator[Problem]:
    known = {t.id for t in content.grimoire.tags}
    for i, x in enumerate(content.ingredients):
        yield from (Problem(f"ingredients[{i}].tags[{j}]", "unknown_id") for j, t in enumerate(x.tags) if t not in known)


def _entry(content: Content, cases: _Cases, where: str, i: int, e: Entry) -> Iterator[Problem]:
    kind, ref = e.about
    pages = content.ingredients if kind == "ingredient" else content.villagers
    if all(p.id != ref for p in pages):
        yield Problem(f"{where}.about.{kind}", "unknown_id")
    if isinstance(e.learned, Used):
        yield from _used(content, f"{where}.learned.used", e.learned.ingredient)
    elif isinstance(e.learned, Made):
        if all(r.id != e.learned.recipe for r in content.recipes):
            yield Problem(f"{where}.learned.recipe", "unknown_id")
    elif isinstance(e.learned, When):
        yield from _when(content, cases, f"{where}.learned", e.learned)
    if e.closes is not None:
        yield from _closes(content, f"{where}.closes", i, e)


def _used(content: Content, where: str, ingredient: str) -> Iterator[Problem]:
    """An ingredient no recipe uses up can never be learned by use."""
    found = next((x for x in content.ingredients if x.id == ingredient), None)
    if found is None:
        yield Problem(where, "unknown_id")
    elif found.kept or all(x != ingredient for r in content.recipes for x, _ in r.inputs):
        yield Problem(where, "never_used")


def _when(content: Content, cases: _Cases, where: str, when: When) -> Iterator[Problem]:
    """As a scene's `when`, and never one that already holds when the game starts: such an entry is written from the
    start and should say so by having no `learned`."""
    if when.trust is not None:
        yield from trust_when(content, where, when, False)
        start = band(_START, when.trust)
        yield from (Problem(f"{where}.is[{j}]", "holds_at_start") for j, x in enumerate(when.states) if x == start)
        return
    if when.hold is not None:
        yield from hold_when(where, when, False)
        start = HOLD_BANDS.get(when.hold, ("",))[0]
        yield from (Problem(f"{where}.is[{j}]", "holds_at_start") for j, x in enumerate(when.states) if x == start)
        return
    beats = {v.id for v in content.visits} | {s.id for s in content.scenes}
    if when.beat not in beats:
        yield Problem(f"{where}.beat", "unknown_id")
        return
    can = beat_states(content, *cases, when.beat)
    for j, x in enumerate(when.states):
        if x not in can:
            yield Problem(f"{where}.is[{j}]", "unknown_state")
        elif x == "unmet":
            yield Problem(f"{where}.is[{j}]", "holds_at_start")


def _closes(content: Content, where: str, i: int, e: Entry) -> Iterator[Problem]:
    """Only a written entry can close one, and only an earlier guess or gap on the same page."""
    entries = content.grimoire.entries
    target = next((j for j, t in enumerate(entries) if t.id == e.closes), None)
    if target is None:
        yield Problem(where, "unknown_id")
        return
    t = entries[target]
    if e.learned is None or target >= i or t.kind == "fact" or t.about != e.about:
        yield Problem(where, "cannot_close")
