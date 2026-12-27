"""Who asked for a keeping is recorded ("Never asked, never owed"): Bryony may finish asking for Gran, or the player may ask
for it. Either way Gran is kept for the same years; only who asked differs."""
import pytest

from gotobeds_app.services import shipped
from gotobeds_app.engine import (
    Choose, EndSlot, State, Terms, Thread, World, apply, counter, never_asked, new_game, night_work,
    years_spent)
from gotobeds_app.minigames.ring import winners

from tests.content.customers.story_world import story_world
from tests.guided import unheld

LIB = shipped()
VISIT = "bryony_keep_gran"


def at_counter(world: World) -> State:
    """Every earlier beat let go, until Bryony is asking."""
    state = new_game(1, world)
    while counter(state, world) != VISIT:
        state = apply(state, unheld(state, world, EndSlot()), world)
    return state


def to_night(state: State, world: World) -> State:
    while state.slot.value != "night":
        state = apply(state, EndSlot(), world)
    return state


def winning_ring() -> tuple[str, ...]:
    [won] = winners(LIB.threadings["gran_keeping"])
    return won.charms


@pytest.mark.parametrize(("pick", "asker", "untied"), [("bryony_asked", "bryony", False), ("you_asked", "shop", True)])
def test_who_asked_is_recorded_and_gran_is_kept_for_the_usual_years(pick: str, asker: str, untied: bool) -> None:
    world = story_world(LIB)
    state = at_counter(world)
    assert never_asked(state, "bryony")
    chosen = apply(apply(state, Choose(VISIT, pick), world), Terms(VISIT, "bryony_nothing"), world)
    assert chosen.asked == (("gran", asker),) and never_asked(chosen, "bryony") is untied
    assert counter(chosen, world) is None and [(o.visit, o.works, o.outcome) for o in chosen.ledger] == [(VISIT, "gran", pick)]
    night = to_night(chosen, world)
    [work] = night_work(night, world)
    assert (work.ring, work.years, work.refused) == ("gran", 3, None)
    tied = apply(night, Thread(VISIT, winning_ring()), world)
    assert dict(tied.results)[VISIT] == "gran_kept" and years_spent(tied, world) == 3
    assert [h.ring for h in tied.wall] == ["kit", "gran"] and never_asked(tied, "bryony") is untied
