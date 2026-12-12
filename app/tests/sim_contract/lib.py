"""The shipped content, loaded once, and the worlds the planted tests need."""

from dataclasses import replace
from functools import cache

from gotobeds_app.content import Library
from gotobeds_app.services import shipped
from gotobeds_app.engine import SLOT_HOURS, Days, Make, Next, Slot, State, World, apply, new_game
from gotobeds_app.engine.marsh.posts import WORKINGS_TO_POST
from gotobeds_app.sim import Run, play
from gotobeds_app.sim.run import steps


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


def ordinary_customers_remedies(run: Run) -> tuple[int, int]:
    """The remedies `run` made, and the hand-overs it took, for the ordinary customers' promises: a pool visit's reply that
    hands a remedy over."""
    world, pool = library().world(), library().content.customers
    assert pool is not None
    owed = {r.hands_over for v in library().content.visits if v.id in pool.visits for r in v.on_outcome.values() if r.hands_over}
    makes = {r.id for r in world.content.recipes if r.makes in owed}
    handed = sum(b in pool.visits and r != "none" and any(o.visit == b and o.owes for o in before.ledger)
                 for before, after in steps(run, world) if after is not None for b, r in after.results[len(before.results):])
    return sum(isinstance(c, Make) and c.recipe in makes for c in run.log), handed


def stood_at_the_step(came: tuple[str, ...]) -> Run:
    """A run cut short on day 2 that reads as having brought Ebba to the back step and as having brought `came`: for a test
    that judges what a sweep's runs hold, the whole-year play it stands in for being the sweep's own."""
    run = play(library(), 1, "diligent", 2, checked=False)
    state = replace(run.state, workings=((1, "walk"),) * WORKINGS_TO_POST[-1], results=(*run.state.results, *((b, "came") for b in came)))
    return replace(run, state=state)
