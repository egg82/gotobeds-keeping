"""Getting a walked save past the guided First. Its visit holds the day while it is at the counter (`engine.guided_open`):
the engine refuses letting it go and ending or waiting out the slot, as the page offers none of them, so a test that walks
a save from a new game serves it first. It serves the one answer that leaves no promise on the ledger and no trust moved,
which is what letting the visit go used to leave."""
from gotobeds_app import engine
from gotobeds_app.engine.counter.guided import refusal
from gotobeds_app.services import shipped


def _neutral(state: engine.State, world: engine.World, visit: str) -> engine.Serve:
    case = shipped().cases[world.content.visit_by_id[visit].case or ""]
    for condition, remedies in case.treats.items():
        for remedy in remedies:
            serve = engine.Serve(visit, condition, remedy)
            after = engine.apply(state, serve, world)
            if after.trust == state.trust and after.ledger == state.ledger and after.results != state.results:
                return serve
    raise AssertionError(f"{visit} has no answer that leaves no promise and moves no trust")


def unheld(state: engine.State, world: engine.World, command: engine.Command) -> engine.Command:
    """`command`, or, when the guided visit at the counter would refuse it, that visit served as above."""
    visit = engine.guided_open(state, world)
    return command if visit is None or refusal(state, world, command) is None else _neutral(state, world, visit)


def past_guided(state: engine.State, world: engine.World) -> engine.State:
    """`state`, with the guided visit at the counter served as above when there is one; unchanged otherwise."""
    visit = engine.guided_open(state, world)
    return state if visit is None else engine.apply(state, _neutral(state, world, visit), world)


def _first() -> engine.Serve:
    world = shipped().world()
    state = engine.new_game(1, world)
    visit = engine.guided_open(state, world)
    assert visit is not None
    return _neutral(state, world, visit)


FIRST = _first()
"""The guided visit served as `unheld` serves it, for a fixed log that starts from a new game: put it first."""

PROMISE = engine.Serve(FIRST.visit, "bryony_sleepless", "sleep_tea")
"""The guided visit served her sleep tea, which leaves her commission open on the wall: for a walk that needs it open."""
