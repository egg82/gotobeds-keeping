"""Letting a guided First's visit go, which the engine refuses (`engine/counter/guided/__init__.py`): the nearest the page offers is
the answer that leaves no promise on the ledger and moves no trust."""
from gotobeds_app.content import Library
from gotobeds_app.engine import Serve, State, Visit, World, apply, guided_open

LAPSED = "lapsed"
"""The aim for a guided First that stands `"none"`: it cannot be let go, so the run promises work on it and leaves it undone."""


def leaves_alone(state: State, library: Library, world: World, visit: Visit) -> Serve | None:
    """`visit`'s answer that leaves the ledger and trust as they were, when `visit` is the guided First at the counter."""
    case = library.cases.get(visit.case or "")
    if case is None or guided_open(state, world) != visit.id:
        return None
    for condition, remedies in case.treats.items():
        for remedy in remedies:
            serve = Serve(visit.id, condition, remedy)
            after = apply(state, serve, world)
            if after.trust == state.trust and after.ledger == state.ledger and after.results != state.results:
                return serve
    return None


def is_guided(world: World, beat: str) -> bool:
    """Whether `beat` is a guided First's visit."""
    visit = world.content.visit_by_id.get(beat)
    return visit is not None and visit.guided
