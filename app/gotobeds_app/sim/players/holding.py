"""A keeper who holds the years back (`policies/load.py`, `spends_from`): before the first day of a season it pays no
years, turning down at the counter each offer whose pick owes a keeping or calling back and ending the slot on any
working that costs years, read by the same price the page shows (`price.py`). From that day it plays as `player` does.

The rule is a sight, not a date: a keeper who has watched the shop's first season pass before paying with their own
years. It keys on the calendar's season for the day, never on a day number or a scene."""

import functools
import random

from gotobeds_app.content import Library
from gotobeds_app.engine import Calendar, Choose, Command, Decline, EndSlot, State, World
from gotobeds_app.engine.calendar import SEARCH_DAYS

from . import Player
from .price import pays_years


def holding_years(player: Player, season: str) -> Player:
    """`player`, paying no years before the first day of `season`."""
    first: list[int] = []

    @functools.wraps(player)
    def chooser(state: State, library: Library, world: World, rng: random.Random) -> Command:
        command = player(state, library, world, rng)
        first[:] = first or [first_day(library.calendar, season)]
        if state.day < first[0] and pays_years(world, command):
            return Decline(command.visit) if isinstance(command, Choose) else EndSlot()
        return command
    return chooser


def first_day(calendar: Calendar, season: str) -> int:
    """The first game day of `season`, looking `SEARCH_DAYS` ahead."""
    day = next((d for d in range(1, SEARCH_DAYS + 1) if calendar.facts(d).season == season), None)
    if day is None:
        raise ValueError(f"no season {season} in the calendar")
    return day
