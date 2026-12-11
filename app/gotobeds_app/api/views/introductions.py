"""How the shop is being introduced, as the page draws it (docs/decisions/teaching.md, "Every mechanic is pointed at
once, the first time it is needed"): the step now and the bar's controls still greyed, both the engine's
(`engine/counter/introduce.py`)."""

from pydantic import BaseModel

from ... import engine


class IntroductionView(BaseModel):
    id: str
    """What an `introduce` command names to mark it done or skipped."""
    points_at: str
    """The action id (the client's vocabulary) of the control it lights, or "wall" for the notes on the wall."""
    line: str
    """What the shop says, in its voice; for a greyed control, what it says when tapped early."""


class IntroductionsView(BaseModel):
    on: bool
    """The save's "Introduce the shop" switch; an `introduce_shop` command changes it."""
    step: IntroductionView | None
    """The step to show now; None with the switch off, someone at the counter, or nothing whose moment is now. It never
    stops another command: the player may do anything else first."""
    greyed: list[IntroductionView]
    """The bar's controls still greyed, each with the step that introduces it; tapping one sends its `introduce` and
    opens it. Empty with the switch off."""
    tidy: IntroductionView | None
    """The shelves' step for the first tidy tap: the page shows its line in the shelves sheet and sends `introduce` for it,
    whatever day it is. None with the switch off, an ending fixed, or the step done."""


def _view(intro: engine.Introduction, line: str) -> IntroductionView:
    return IntroductionView(id=intro.id, points_at=intro.points_at, line=line)


def introductions_view(state: engine.State, world: engine.World) -> IntroductionsView:
    now = engine.introduction_step(state, world)
    first = engine.tidy_step(state, world)
    return IntroductionsView(on=state.introducing, step=None if now is None else _view(now, now.line),
                             greyed=[_view(g, g.tapped) for g in engine.greyed(state, world)],
                             tidy=None if first is None else _view(first, first.line))
