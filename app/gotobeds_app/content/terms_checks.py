"""The checks on terms: what a patron may be asked for night work, the grimoire entries a paid secret writes, and a
`when` on terms (the reasons and their `where` paths: `content/__init__.py`)."""

from collections import Counter
from collections.abc import Iterator

from ..engine import TERM_KINDS, Content, Paid, Term, When
from .problem import Problem


def check_terms(content: Content) -> Iterator[Problem]:
    """Every problem with terms: each reply's in visit order, then each grimoire entry keyed on one."""
    lines = {x.id for x in content.lines}
    ingredients = {x.id for x in content.ingredients}
    patrons = {v.id for v in content.villagers if v.role == "patron"}
    kinds = {t.id: t.kind for v in content.visits for r in v.on_outcome.values() for t in r.terms}
    seen: dict[str, set[Term]] = {}
    for t in (t for v in content.visits for r in v.on_outcome.values() for t in r.terms):
        seen.setdefault(t.id, set()).add(t)
    keyed = Counter(e.learned.term for e in content.grimoire.entries if isinstance(e.learned, Paid))
    for i, v in enumerate(content.visits):
        for k, r in v.on_outcome.items():
            w = f"visits[{i}].on_outcome.{k}.terms"
            if r.terms and r.works is None and r.releases is None:
                yield Problem(w, "terms_without_night_work")
            if r.terms and v.villager not in patrons:
                yield Problem(w, "not_patron")
            for j, t in enumerate(r.terms):
                if t.line not in lines:
                    yield Problem(f"{w}[{j}].line", "unknown_id")
                if len(seen[t.id]) > 1:
                    yield Problem(f"{w}[{j}].id", "duplicate_id")
                yield from (Problem(f"{w}[{j}].brings.{x}", "unknown_id") for x, _ in t.brings if x not in ingredients)
                if t.kind == "secret" and keyed[t.id] != 1:
                    yield Problem(f"{w}[{j}]", "secret_without_entry")
    for i, e in enumerate(content.grimoire.entries):
        if isinstance(e.learned, Paid) and kinds.get(e.learned.term) != "secret":
            yield Problem(f"grimoire.entries[{i}].learned.paid", "unknown_id" if e.learned.term not in kinds else "not_secret")


def terms_when(content: Content, where: str, when: When, is_visit: bool) -> Iterator[Problem]:
    """A `when` on a patron's last terms. Terms are still to be taken, so a visit may not wait on them (as on trust)."""
    if all(v.id != when.terms or v.role != "patron" for v in content.villagers):
        yield Problem(f"{where}.terms", "unknown_id")
    for j, x in enumerate(when.states):
        if x not in TERM_KINDS:
            yield Problem(f"{where}.is[{j}]", "unknown_state")
        elif is_visit:
            yield Problem(f"{where}.is[{j}]", "unsettled_state")
