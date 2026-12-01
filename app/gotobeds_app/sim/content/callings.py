"""Every calling case solves: the solver's verdict reused, and a guided First (or a teach) played the way the page will
play it, one allowed action at a time."""

from collections.abc import Mapping

from gotobeds_app.minigames import bottle

from ..violation import CASE_SOLVES, Violation


def _plays_guide(case: bottle.Case, guide: bottle.Guide) -> str | None:
    """Why following `guide` step by step does not end in a calling (a First) or on an answer's first layers (a teach),
    or None when it does."""
    plan = bottle.start(case)
    for _ in guide.steps:
        step = bottle.current_step(guide, plan)
        if step is None or not bottle.allowed(guide, plan, step.act):
            return "the guide stops before its last step"
        if isinstance(step.act, bottle.Seal):
            return None if bottle.seal(case, plan).kind == "called" else "the guided bottle does not call"
        try:
            plan = bottle.add(case, plan, step.act.item)
        except bottle.Refused as refused:
            return f"the guide's step is refused as {refused.reason}"
    if not bottle.is_teach(guide):
        return "the guide never seals"
    starts = any(w[:len(plan.layers)] == plan.layers for w in bottle.winners(case))
    return None if starts and bottle.current_step(guide, plan) is None else "the teach leads away from every answer"


def check_callings(cases: Mapping[str, bottle.Case]) -> list[Violation]:
    """A violation per calling case failing `check_case` and per guide that does not play through."""
    found: list[Violation] = []
    for case_id, case in cases.items():
        verdict = bottle.check_case(case)
        if not verdict.ok:
            found.append(Violation(CASE_SOLVES, f"{case_id} fails {','.join(verdict.failures)}"))
        if case.guide is not None and (why := _plays_guide(case, case.guide)) is not None:
            found.append(Violation(CASE_SOLVES, f"{case_id}: {why}"))
    return found
