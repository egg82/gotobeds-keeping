"""The waits a player draws among: `waitable`'s listing kept for one state, the ids it lists, and the day each lands on."""

from gotobeds_app.engine import State, Waitable, World, holds_through, waitable

_waits_of: list[tuple[State, World, tuple[Waitable, ...]]] = []


def waits(state: State, world: World) -> tuple[Waitable, ...]:
    """`waitable(state, world)`, kept for the state asked about last: one step asks the same state eight times over
    (the player's retries, then every command), and each listing previews every feast and event."""
    if not _waits_of or _waits_of[0][0] is not state or _waits_of[0][1] is not world:
        _waits_of[:] = [(state, world, waitable(state, world))]
    return _waits_of[0][2]


def wait_targets(world: World) -> tuple[str, ...]:
    """The ids `waitable` lists, in its order: every feast, then every event. A draw among them, or a try of each,
    needs no preview."""
    return (*(f.id for f in world.calendar.feasts), *(e.id for e in world.calendar.events))


def arrival(state: State, world: World, wait: Waitable) -> int:
    """The day `wait` lands on, or beyond any horizon when it is refused. The carter's wait refused for lack of anything he
    takes (`no_sourcing_on_arrival`) keeps its place among the draws, so a draw is the same as before the refusal existed."""
    if wait.preview is not None:
        return wait.preview.arrives.day
    arrival = world.calendar.next_start(state.day, wait.id) if wait.refused == "no_sourcing_on_arrival" else None
    return 10**9 if arrival is None else arrival


def ring_horizon(state: State, world: World) -> int:
    """The last day a wait may arrive on without leaving a hanging ring unrenewed: the earliest day a ring still on the
    wall gives way (a ring with no due date never does)."""
    lasts = (last for h in state.wall if (last := holds_through(world, h)) is not None and last >= state.day)
    return min(lasts, default=state.day + 10**6)
