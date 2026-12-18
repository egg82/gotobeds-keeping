"""`apply` asked again of the same state: a player probes whether a command is accepted by applying it, and the run then
applies the one it returns, up to `RETRIES` times over, so the last state's answers are kept until another state is asked."""

from gotobeds_app.engine import Command, Refused, State, World, apply


class _Kept:
    state: State | None = None
    world: World | None = None
    answers: list[tuple[Command, State | Refused]] = []


_kept = _Kept()
"""The state and world the answers are for, then each command asked of them with its state or its refusal."""


def forget() -> None:
    """Drop the kept answers."""
    _kept.state, _kept.world, _kept.answers = None, None, []


def applied(state: State, command: Command, world: World) -> State:
    """`apply(state, command, world)`, raising what it raises; the same objects asked again are answered from the last
    answer. A state is never changed, so an answer stays true for as long as its state is the one asked."""
    if _kept.state is not state or _kept.world is not world:
        _kept.state, _kept.world, _kept.answers = state, world, []
    for asked, answer in _kept.answers:
        if asked == command:
            if isinstance(answer, Refused):
                raise answer
            return answer
    try:
        after = apply(state, command, world)
    except Refused as refused:
        _kept.answers.append((command, refused))
        raise
    _kept.answers.append((command, after))
    return after
