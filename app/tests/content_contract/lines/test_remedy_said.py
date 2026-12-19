"""A remedy a line can name has the words a villager says it in (docs/decisions/counter.md, "The front room's ordinary customers"):
every remedy row of a case that a `given` line can reach carries a `said`. The `given` lines reach the rows of the cases
of every pool visit that tells right from wrong (its season's first case), except those marked `no_dose`, and every row of
the case of a diagnosis visit a scene's `when` keys on that has a `given` line."""
from dataclasses import replace

from gotobeds_app import engine
from gotobeds_app.content.diagnosis import CaseDiagnosis
from gotobeds_app.engine.standing.first_case import tells
from gotobeds_app.minigames import diagnosis as minigame
from gotobeds_app.services import shipped

LIBRARY = shipped()
CONTENT = LIBRARY.content


def reached(content: engine.Content, cases: dict[str, minigame.Case]) -> set[tuple[str, str]]:
    """The (case id, remedy id) rows a `given` line can name."""
    found: set[tuple[str, str]] = set()
    pool = content.customers
    for visit_id in () if pool is None else pool.visits:
        visit = content.visit_by_id[visit_id]
        if visit.case is not None and tells(CaseDiagnosis(cases[visit.case]), visit):
            found |= {(visit.case, r.id) for r in cases[visit.case].remedies if not r.no_dose}
    given = {ln.id for ln in content.lines if any(s.fills == "given" for s in ln.spans)}
    for scene in content.scenes:
        visit = content.visit_by_id.get("" if scene.when is None or scene.when.beat is None else scene.when.beat)
        if given & set(scene.lines) and visit is not None and visit.case is not None:
            found |= {(visit.case, r.id) for r in cases[visit.case].remedies}
    return found


def unsaid(content: engine.Content, cases: dict[str, minigame.Case]) -> list[str]:
    return sorted(f"{case}.{remedy}" for case, remedy in reached(content, cases)
                  if next(r for r in cases[case].remedies if r.id == remedy).said is None)


def test_every_remedy_a_given_line_can_reach_has_its_words() -> None:
    assert unsaid(CONTENT, dict(LIBRARY.cases)) == []


def test_the_check_reaches_the_cases_it_checks() -> None:
    rows = reached(CONTENT, dict(LIBRARY.cases))
    assert len(rows) >= 150 and ("cough_chesty", "horehound") in rows
    assert len({r.said for case, remedy in rows for r in LIBRARY.cases[case].remedies if r.id == remedy}) == 19


def test_a_reachable_remedy_with_no_words_fails() -> None:
    cases = dict(LIBRARY.cases)
    case = cases["cough_chesty"]
    cases["cough_chesty"] = replace(case, remedies=tuple(replace(r, said=None) if r.id == "horehound" else r for r in case.remedies))
    assert unsaid(CONTENT, cases) == ["cough_chesty.horehound"]
