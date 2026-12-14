"""The checks on the grimoire: ingredients' tags, each entry's page, `learned` and `closes`, and case records (the
reasons and their `where` paths: `content/__init__.py`)."""

from collections.abc import Iterator, Mapping

from ..engine import YOURS, HOLD_BANDS, TRUST_FOR, WORKING_KINDS, Achievement, Concluded, Content, Entry, Found, Made, Met, Shown, Slot, State, Used, When, band, read_when
from ..minigames import diagnosis, forget, ring
from .callings import BottleCalling
from .unthreadings import Unthreading
from .endings.checks import ending_when
from .news.checks import said_when
from .problem import Problem
from .when_checks import NO_FORGETTINGS, asked_when, beat_states, conditions, hold_when, trust_when

_Cases = tuple[Mapping[str, ring.Case], Mapping[str, Unthreading], Mapping[str, BottleCalling], Mapping[str, forget.Case]]
"""The threading, unthreading, calling and forgetting cases a beat's outcomes come from (`when_checks.beat_states`)."""
_START = State(seed=0, day=1, slot=Slot.MORNING, hours_left=0, turn=0)


def check_grimoire(content: Content, threadings: Mapping[str, ring.Case],
                   unthreadings: Mapping[str, Unthreading],
                   callings: Mapping[str, BottleCalling] | None = None,
                   forgettings: Mapping[str, forget.Case] = NO_FORGETTINGS,
                   diagnoses: Mapping[str, diagnosis.Case] | None = None) -> tuple[Problem, ...]:
    """Every problem with the grimoire: ingredients' tags first, then each entry in data order, then case records
    (`diagnoses`, the diagnosis cases, give each answer's phrase)."""
    cases = (threadings, unthreadings, callings or {}, forgettings)
    return (*_tags(content), *(p for i, e in enumerate(content.grimoire.entries)
                               for p in _entry(content, cases, f"grimoire.entries[{i}]", i, e)),
            *_case_records(content, diagnoses or {}))


def _tags(content: Content) -> Iterator[Problem]:
    known = {t.id for t in content.grimoire.tags}
    for i, x in enumerate(content.ingredients):
        yield from (Problem(f"ingredients[{i}].tags[{j}]", "unknown_id") for j, t in enumerate(x.tags) if t not in known)


def _entry(content: Content, cases: _Cases, where: str, i: int, e: Entry) -> Iterator[Problem]:
    kind, ref = e.about
    pages = content.ingredients if kind == "ingredient" else content.villagers
    if kind == "list" and ref == YOURS:
        yield from _yours(content, f"{where}.learned", e)
    elif all(p.id != ref for p in pages):
        yield Problem(f"{where}.about.{kind}", "unknown_id")
    elif kind in ("way", "list") and all(v.id != ref or v.role != "patron" for v in content.villagers):
        yield Problem(f"{where}.about.{kind}", "not_patron")
    if kind == "list" and e.learned is None:
        yield Problem(f"{where}.learned", "missing_field")
    if kind == "list" and isinstance(e.learned, When):
        yield from _not_forgotten(content, cases[3], f"{where}.learned", e.learned)
    if e.counts_when_learned and (e.learned is None or kind != "way"):
        yield Problem(f"{where}.counts_when_learned", "counts_without_learning" if e.learned is None else "counts_off_a_way")
    if e.finishes:
        yield from _finishes(content, f"{where}.finishes", i, e)
    if isinstance(e.learned, Used):
        yield from _used(content, f"{where}.learned.used", e.learned.ingredient)
    elif isinstance(e.learned, Made):
        if all(r.id != e.learned.recipe for r in content.recipes):
            yield Problem(f"{where}.learned.recipe", "unknown_id")
    elif isinstance(e.learned, Found):
        if all(s.id != e.learned.shelf or not s.clue for s in content.shelves):
            yield Problem(f"{where}.learned.clue", "unknown_id")
    elif isinstance(e.learned, Met):
        if all(v.id != e.learned.villager for v in content.villagers):
            yield Problem(f"{where}.learned.met", "unknown_id")
    elif isinstance(e.learned, Shown):
        if e.learned.beat not in content.visit_by_id and e.learned.beat not in content.scene_by_id:
            yield Problem(f"{where}.learned.shown", "unknown_id")
    elif isinstance(e.learned, When):
        yield from _when(content, cases, f"{where}.learned", e.learned)
    if e.closes is not None:
        yield from _closes(content, f"{where}.closes", i, e)


def _yours(content: Content, where: str, e: Entry) -> Iterator[Problem]:
    """The shopkeeper's own line is written only by Everyone else is all right: its `learned` is a `when` on a scene that
    waits on an ending of that kind."""
    hardest = {x.id for x in content.endings.endings if x.kind == "everyone_else"} if content.endings else set[str]()
    beat = e.learned.beat if isinstance(e.learned, When) else None
    scene = next((s for s in content.scenes if s.id == beat), None)
    when = None if scene is None else read_when(content, scene)
    if when is None or not any(c.ending in hardest for c in when.conditions):
        yield Problem(where, "not_hardest")


def _not_forgotten(content: Content, forgettings: Mapping[str, forget.Case], where: str, when: When) -> Iterator[Problem]:
    """A name goes on Ebba's list when a patron lets go without forgetting, so no list entry keys on a forgetting's
    outcome (docs/decisions/marsh.md, "A name on Ebba's list is written once, and the water mark moves")."""
    visit = next((v for v in content.visits if v.id == when.beat), None)
    forgotten = {o for r in (visit.on_outcome.values() if visit else ()) if r.forgets in forgettings
                 for o in forgettings[r.forgets or ""].outcomes.values()}
    yield from (Problem(f"{where}.is[{j}]", "forgetting_lets_go") for j, x in enumerate(when.states) if x in forgotten)


def _used(content: Content, where: str, ingredient: str) -> Iterator[Problem]:
    """An ingredient no recipe uses up can never be learned by use."""
    found = next((x for x in content.ingredients if x.id == ingredient), None)
    if found is None:
        yield Problem(where, "unknown_id")
    elif found.kept or all(x != ingredient for r in content.recipes for x, _ in r.inputs):
        yield Problem(where, "never_used")


def _finishes(content: Content, where: str, i: int, e: Entry) -> Iterator[Problem]:
    """Only an entry on a way's page whose `learned` is a `when` can finish it, and only one per way."""
    if e.about[0] != "way" or not isinstance(e.learned, When):
        yield Problem(where, "cannot_finish")
    elif any(x.finishes and x.about == e.about for x in content.grimoire.entries[:i]):
        yield Problem(where, "duplicate_finish")


def _when(content: Content, cases: _Cases, where: str, when: When) -> Iterator[Problem]:
    """Each condition as a scene's `when`, and never one alone that already holds when the game starts: such an entry
    is written from the start and should say so by having no `learned`."""
    found = list(conditions(when, where))
    for at, c in found:
        yield from _condition(content, cases, at, c, len(found) == 1)


def _condition(content: Content, cases: _Cases, where: str, when: When, alone: bool) -> Iterator[Problem]:
    if when.asked is not None:
        yield from asked_when(content, where, when, False)
        yield from (Problem(f"{where}.is[{j}]", "holds_at_start") for j, x in enumerate(when.states) if alone and x == "never")
        return
    if when.trust is not None:
        yield from trust_when(content, where, when, None)
        start = band(_START, when.trust)
        yield from (Problem(f"{where}.is[{j}]", "holds_at_start") for j, x in enumerate(when.states) if alone and x == start)
        return
    if when.said is not None:
        yield from said_when(content, where, when, False)
        return
    if when.on_ending:
        yield from ending_when(content, where, when, "", False)
        return
    if when.hold is not None:
        yield from hold_when(where, when, False)
        start = HOLD_BANDS.get(when.hold, ("",))[0]
        yield from (Problem(f"{where}.is[{j}]", "holds_at_start") for j, x in enumerate(when.states) if alone and x == start)
        return
    beats = {v.id for v in content.visits} | {s.id for s in content.scenes}
    if when.beat not in beats:
        yield Problem(f"{where}.beat", "unknown_id")
        return
    can = beat_states(content, cases[0], cases[1], when.beat, cases[2], cases[3])
    for j, x in enumerate(when.states):
        if x not in can:
            yield Problem(f"{where}.is[{j}]", "unknown_state")
        elif alone and x == "unmet":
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


def _case_records(content: Content, diagnoses: Mapping[str, diagnosis.Case]) -> Iterator[Problem]:
    """Each entry's record, in data order; then, once the grimoire has any record, the words they share, each diagnosis
    visit with none, each answer of a recorded visit's case with no phrase saying what was done, and each condition of
    such a case that shows more than two rows the other way from the truth (a wrong answer's record names at most two)."""
    recorded: set[str] = set()
    for i, e in enumerate(content.grimoire.entries):
        where = f"grimoire.entries[{i}]"
        if isinstance(e.learned, Concluded):
            yield from _record(content, where, e, e.learned.visit in recorded)
            recorded.add(e.learned.visit)
        elif e.went:
            yield Problem(f"{where}.went", "went_without_case")
    if not recorded:
        return
    if content.grimoire.record is None:
        yield Problem("grimoire.record", "missing_field")
    yield from (Problem(f"visits[{i}]", "missing_record") for i, v in enumerate(content.visits)
                if v.kind == "diagnosis" and v.id not in recorded)
    cases = dict.fromkeys(v.case for v in content.visits if v.id in recorded and v.case in diagnoses)
    yield from (Problem(f"cases.{c}.remedies[{j}]", "missing_phrase") for c in cases if c is not None
                for j, r in enumerate(diagnoses[c].remedies) if r.did is None)
    yield from (Problem(f"cases.{c}.conditions[{j}]", "too_many_misread") for c in cases if c is not None
                for j, k in enumerate(diagnoses[c].conditions)
                if len(diagnosis.clashes(k, diagnoses[c].truth, diagnoses[c].marked)) > 2)


def _record(content: Content, where: str, e: Entry, again: bool) -> Iterator[Problem]:
    """A record is the shopkeeper's fact on its visit's villager's page, one per visit, saying how every outcome went."""
    visit = next((v for v in content.visits if isinstance(e.learned, Concluded) and v.id == e.learned.visit), None)
    if visit is None or visit.kind != "diagnosis":
        yield Problem(f"{where}.learned.case", "unknown_id" if visit is None else "not_diagnosis")
        return
    if again:
        yield Problem(f"{where}.learned.case", "duplicate_record")
    if e.about != ("villager", visit.villager):
        yield Problem(f"{where}.about", "wrong_page")
    if e.hand != "mine" or e.kind != "fact":
        yield Problem(f"{where}.hand" if e.hand != "mine" else f"{where}.kind", "bad_value")
    went = [k for k, _ in e.went]
    yield from (Problem(f"{where}.went", "missing_outcome", (o,)) for o in visit.on_outcome if o not in went)
    yield from (Problem(f"{where}.went.{k}", "unknown_outcome") for k in went if k not in visit.on_outcome)


def check_achievements(content: Content) -> tuple[Problem, ...]:
    """What each jar's `earned_by` names (`engine/content/kinds/achievements.py`), in data order."""
    return tuple(p for i, a in enumerate(content.achievements) for p in _achievement(content, f"achievements[{i}].earned_by.{a.by}", a))


def _achievement(content: Content, where: str, a: Achievement) -> Iterator[Problem]:
    finishing = {e.about[1] for e in content.grimoire.entries if e.about[0] == "way" and e.finishes}
    listed = {e.about[1] for e in content.grimoire.entries if e.about[0] == "list"}
    none: set[str] = set()
    known: dict[str, set[str]] = {"way": finishing, "named": listed | {"any"}, "saltcote": {"changed"} if content.saltcote else none,
             "working": set(WORKING_KINDS), "met": set(TRUST_FOR),
             "ending": {e.id for e in content.endings.endings} if content.endings else none}
    if a.of not in known[a.by]:
        yield Problem(where, "unknown_id")
