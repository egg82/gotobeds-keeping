"""The story events a day holds (`days_passed.story_events`): a day the story fills that the strip names before it
passes and the skip line says as it does, once the beat that makes it public has been shown."""

from .... import engine
from ....engine.content.kinds.days_passed import StoryEvent


def story_events(state: engine.State, world: engine.World) -> dict[int, StoryEvent]:
    """The story events the player knows of, by day."""
    passed = world.content.days_passed
    if passed is None:
        return {}
    shown = engine.shown(state)
    return {e.day: e for e in passed.story_events if e.beat in shown}
