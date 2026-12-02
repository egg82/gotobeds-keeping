"""Every case solves and has no shortcut: the content checks and the solver's verdict, reused, then each winning answer
served through the engine's own `Diagnosis`; ring threading, releasing and forgetting cases through `threadings.py`
(a releasing as its ring first hangs, unless every visit owing it waits on an earlier releasing on the ring: the content
check plays it from the starts after that one), calling cases through `callings.py`."""

from gotobeds_app.content import Library, check_content
from gotobeds_app.content.unthread_checks import meets, needs
from gotobeds_app.engine import Refused
from gotobeds_app.minigames.diagnosis import check_case, winners

from .callings import check_callings
from .threadings import check_forgettings, check_threadings, check_unthreadings
from ..violation import CASE_SOLVES, Violation


def check_cases(library: Library) -> list[Violation]:
    """A violation per content problem (`check_content`), per case failing `check_case` (its failure codes) and per
    winning answer the engine refuses or that gives an outcome other than its remedy's; then `check_threadings`,
    `check_unthreadings`, `check_callings` and `check_forgettings`."""
    found = [Violation(CASE_SOLVES, f"{p.where}: {p.reason}") for p in check_content(library.content, library.calendar, library.cases)]
    diagnoses = library.world().cases
    for case_id, case in library.cases.items():
        verdict = check_case(case)
        if not verdict.ok:
            found.append(Violation(CASE_SOLVES, f"{case_id} fails {','.join(verdict.failures)}"))
        for answer in winners(case):
            try:
                outcome = diagnoses[case_id].serve(answer.condition, answer.remedy)
            except Refused as refused:
                found.append(Violation(CASE_SOLVES, f"{case_id}: the winning answer is refused as {refused.reason}"))
                continue
            if outcome != case.remedy(answer.remedy).outcome:
                found.append(Violation(CASE_SOLVES, f"{case_id}: the winning answer gives another outcome"))
    rings = {u.ring for u in library.unthreadings.values()}
    owed = {k: n for r in rings for k, n in needs(library.content, {k: u for k, u in library.unthreadings.items() if u.ring == r}).items()}
    releasing = {k: u.case for k, u in library.unthreadings.items() if meets(owed[k], ((), ()))}
    callings = {k: c.case for k, c in library.callings.items()}
    return (found + check_threadings(library.threadings) + check_unthreadings(releasing) + check_callings(callings)
            + check_forgettings(library.forgettings))
