"""What each herb of a winning plan does once the bundle is lit, in the reading's own terms: the line a derived walk gives
as the step's why (`solver.walk`)."""
from .model import Case, Plan
from .rules import reading


def finished(case: Case, plan: Plan) -> dict[str, str]:
    """For the lit herb and the wet herb of `plan`, what each does once the bundle is lit: a herb burning takes its memory
    (a smoke's herb sends up its smoke), a wet herb keeps it. A herb with nothing to take or keep has no line."""
    burnt = reading(case, plan).burnt
    out: dict[str, str] = {}
    for herb_id in (plan.light, plan.wet):
        if herb_id is None:
            continue
        herb = case.herb(herb_id)
        if herb_id in burnt and herb.memory is not None:
            out[herb_id] = f"{herb.short}: when it burns, this memory goes: {herb.memory}."
        elif herb_id in burnt and herb.effect is not None:
            out[herb_id] = f"{herb.short}: it burns, and its smoke {herb.effect}."
        elif herb_id == plan.wet and herb.memory is not None:
            out[herb_id] = f"{herb.short}: wet, it keeps this memory: {herb.memory}."
        elif herb_id == plan.wet and herb.effect is not None:
            out[herb_id] = f"{herb.short}: wet, it keeps out its smoke, which {herb.effect}."
    return out
