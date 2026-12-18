"""`apply` asked again of the same state: a player probes whether a command is accepted by applying it, and the run then
applies the one it returns, up to `RETRIES` times over, so the last state's answers are kept until another state is asked."""

from gotobeds_app.engine import Command, Refused, State, World, apply

_kept: list[object] = [None, None, []]
"""The state and world the answers are for, then each command asked of them with its state or its refusal."""


def forget() -> None:
    """Drop the kept answers."""
    _kept[:] = [None, None, []]


def applied(state: State, command: Command, world: World) -> State:
    """`apply(state, command, world)`, raising what it raises; the same objects asked again are answered from the last
    answer. A state is never changed, so an answer stays true for as long as its state is the one asked."""
    if _kept[0] is not state or _kept[1] is not world:
        _kept[:] = [state, world, []]
    answers: list[tuple[Command, State | Refused]] = _kept[2]  # type: ignore[assignment]
    for asked, answer in answers:
        if asked == command:
            if isinstance(answer, Refused):
                raise answer
            return answer
    try:
        after = apply(state, command, world)
    except Refused as refused:
        answers.append((command, refused))
        raise
    answers.append((command, after))
    return after
