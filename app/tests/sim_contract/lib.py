"""The shipped content, loaded once, and the worlds the planted tests need."""

from dataclasses import replace
from functools import cache

from gotobeds_app.content import Library, load_content
from gotobeds_app.engine import Days, World


@cache
def library() -> Library:
    return load_content()


def day_one_world() -> World:
    """The shipped world with only day 1 played, so a wait may pass the days after it."""
    world = library().world()
    played = tuple(d for d in world.content.days.played if d.day == 1)
    return World(world.calendar, replace(world.content, days=Days(played, ())), world.cases)
