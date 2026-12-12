"""The one failure the acceptance fork forgives (docs/decisions/principles.md, "Every shown number comes true"): the work
can't be made because a book absence decided after the acceptance, by the player's own later readings, has the county
holding Ebba's recipe book on every day left. Narrow on both counts, and counted rather than silent (`check.py`)."""

from dataclasses import replace

from gotobeds_app.content import Library
from gotobeds_app.engine import Open, State, World
from gotobeds_app.engine.marsh.assessor import book_absences

from .fork import search


def late_absence(accepted: State, seen: tuple[State, ...], world: World, due: int) -> bool:
    """A book absence the search reached that `accepted` did not know overlaps the days from acceptance to `due`."""
    known = set(book_absences(accepted, world))
    return any(away not in known and away[0] <= due and away[1] > accepted.day
               for state in seen for away in book_absences(state, world))


def book_home(world: World) -> World:
    """`world` with the county never taking the book: `book_away` is gone, every other refusal stays."""
    law = world.content.assessor
    if law is None:
        return world
    stages = tuple(replace(s, book_away_days=0) for s in law.stages)
    return replace(world, content=replace(world.content, assessor=replace(law, stages=stages)))


def forgiven(fork: State, accepted: State, seen: tuple[State, ...], library: Library, world: World, entry: Open, budget: int) -> bool:
    """The failed fork `seen` is forgiven: a late absence overlaps its window (`late_absence`), and with the book home on
    every day the same search finishes the work, so `book_away` was the only refusal in its way."""
    return late_absence(accepted, seen, world, entry.due) and search(fork, library, book_home(world), entry, budget).found is True
