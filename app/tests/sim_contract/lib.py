"""The shipped content, loaded once, and the worlds the planted tests need."""

from dataclasses import replace
from functools import cache

from gotobeds_app.content import Library
from gotobeds_app.services import shipped
from gotobeds_app.engine import Days, World


@cache
def library() -> Library:
    return shipped()


def day_one_world() -> World:
    """The shipped world with only day 1 played, so a wait may pass the days after it."""
    world = library().world()
    played = tuple(d for d in world.content.days.played if d.day == 1)
    return World(world.calendar, replace(world.content, days=Days(played, ())), world.cases)


LATER = next(d.day for d in library().content.days.played if d.day > 7)
"""The first played day after the shipped arc's end (day 7): where the shipped content's chapter skip lands."""


def week_one_world() -> World:
    """The shipped world with only week one's played days: the content logs stored before later days existed were
    played against."""
    world = library().world()
    played = tuple(d for d in world.content.days.played if d.day <= 7)
    return replace(world, content=replace(world.content, days=Days(played, world.content.days.unplaced)))
