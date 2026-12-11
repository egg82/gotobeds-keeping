"""The shipped content, loaded once, and the worlds the planted tests need."""

from dataclasses import replace
from functools import cache

from gotobeds_app.content import Library
from gotobeds_app.services import shipped
from gotobeds_app.engine import SLOT_HOURS, Days, Next, Slot, State, World, apply, new_game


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


def bryony_at_the_counter(day: int) -> tuple[State, World]:
    """The shipped world on the morning of `day` (4 or 72: her unguided visits that offer sundew), with Bryony at the
    counter and a sleep tea on the shelf. Built, not played: the later day follows her day-23 ask let go, which is what
    brings her to the cottage."""
    world = library().world()
    state = new_game(0, world)
    if day > 22:
        state = apply(replace(state, day=23), Next(), world)
    state = replace(state, day=day, slot=Slot.MORNING, hours_left=SLOT_HOURS[Slot.MORNING], stock=tuple(sorted((*state.stock, ("sleep_tea", 1)))))
    return state, world
