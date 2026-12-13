"""Steering a `when` on `lapsed` (`engine/standing/lapsed.py`): a run aimed `lapsed:<outcome>` at a visit gives the reply
with that outcome, which promises work, then leaves the visit alone until the promise lapses (`steer.py`). `"never"` has
no aims of its own: the steered player keeps every promise it makes."""

from gotobeds_app.engine import When, World
from gotobeds_app.engine.standing.lapsed import NEVER

LAPSE = "lapsed:"
"""The state of an aim that makes a visit's promise and lets it lapse: `lapsed:<outcome>`."""


def lapse_visit(world: World, c: When, state: str) -> str | None:
    """The first of the visits `c` names with a reply whose outcome is `state`, or None for `"never"`."""
    if state == NEVER:
        return None
    return next(v for v in c.lapsed or () if (found := world.content.visit_by_id.get(v)) is not None and state in found.on_outcome)
