"""Every ring threading, releasing and forgetting case solves: the solver's verdict reused, and a guided First played the
way the page will play it, one allowed action at a time."""

from collections.abc import Mapping

from gotobeds_app.minigames import forget, ring
from gotobeds_app.minigames.ring import unthread

from ..violation import CASE_SOLVES, Violation


def _plays_guide(case: ring.Case, guide: ring.Guide) -> str | None:
    """Why following `guide` step by step does not end in a held ring, or None when it does."""
    plan = ring.start(case)
    for _ in guide.steps:
        step = ring.current_step(guide, plan)
        if step is None or not ring.allowed(guide, plan, step.act):
            return "the guide stops before its commit"
        if isinstance(step.act, ring.Commit):
            held = ring.commit(case, plan).kind == "held"
            return None if held else "the guided ring does not hold"
        try:
            plan = ring.place(case, plan, step.act.charm, step.act.at)
        except ring.Refused as refused:
            return f"the guide's step is refused as {refused.reason}"
    return "the guide never commits"


def check_threadings(threadings: Mapping[str, ring.Case]) -> list[Violation]:
    """A violation per case failing `check_case` (its failure codes) and per guided First that does not play through,
    step by step, to a held ring."""
    found: list[Violation] = []
    for case_id, case in threadings.items():
        verdict = ring.check_case(case)
        if not verdict.ok:
            found.append(Violation(CASE_SOLVES, f"{case_id} fails {','.join(verdict.failures)}"))
        if case.guide is not None and (why := _plays_guide(case, case.guide)) is not None:
            found.append(Violation(CASE_SOLVES, f"{case_id}: {why}"))
    return found


def _plays_release_guide(case: unthread.Case, guide: unthread.Guide) -> str | None:
    """Why following `guide` step by step does not end in a releasing, or None when it does."""
    plan = unthread.start(case)
    for _ in guide.steps:
        step = unthread.current_step(guide, plan)
        if step is None or not unthread.allowed(guide, plan, step.act):
            return "the guide stops before its commit"
        if isinstance(step.act, unthread.Commit):
            return None if unthread.commit(case, plan).kind == "released" else "the guided plan does not release"
        try:
            plan = unthread.take(case, plan, step.act.charm)
        except unthread.Refused as refused:
            return f"the guide's step is refused as {refused.reason}"
    return "the guide never commits"


def check_unthreadings(cases: Mapping[str, unthread.Case]) -> list[Violation]:
    """A violation per releasing case failing `check_case` and per guided First that does not play through to a
    releasing."""
    found: list[Violation] = []
    for case_id, case in cases.items():
        verdict = unthread.check_case(case)
        if not verdict.ok:
            found.append(Violation(CASE_SOLVES, f"{case_id} fails {','.join(verdict.failures)}"))
        if case.guide is not None and (why := _plays_release_guide(case, case.guide)) is not None:
            found.append(Violation(CASE_SOLVES, f"{case_id}: {why}"))
    return found


def _plays_burn_guide(case: forget.Case, guide: forget.Guide) -> str | None:
    """Why following `guide` step by step does not end in a forgetting, or None when it does."""
    plan = forget.start(case)
    for _ in guide.steps:
        step = forget.current_step(guide, plan)
        if step is None or not forget.allowed(guide, plan, step.act):
            return "the guide stops before its commit"
        try:
            match step.act:
                case forget.Commit():
                    return None if forget.commit(case, plan).kind == "forgotten" else "the guided plan does not forget"
                case forget.Light(herb=h):
                    plan = forget.light(case, plan, h)
                case forget.Wet(herb=h):
                    plan = forget.wet(case, plan, h)
                case forget.Cut(tie=t):
                    plan = forget.cut(case, plan, t)
        except forget.Refused as refused:
            return f"the guide's step is refused as {refused.reason}"
    return "the guide never commits"


def check_forgettings(cases: Mapping[str, forget.Case]) -> list[Violation]:
    """A violation per forgetting case failing `check_case` and per guided First that does not play through to a
    forgetting."""
    found: list[Violation] = []
    for case_id, case in cases.items():
        verdict = forget.check_case(case)
        if not verdict.ok:
            found.append(Violation(CASE_SOLVES, f"{case_id} fails {','.join(verdict.failures)}"))
        if case.guide is not None and (why := _plays_burn_guide(case, case.guide)) is not None:
            found.append(Violation(CASE_SOLVES, f"{case_id}: {why}"))
    return found
