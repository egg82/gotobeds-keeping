"""A chosen second chance stays at the counter until its price is answered (docs/decisions/counter.md, "A beat at the
counter stays until it goes"): choosing the pick writes the standing its own `when` reads, so the visit stops holding,
and a scene or customer waiting behind it must not take the counter while its terms are still being asked."""
from dataclasses import replace

import pytest

from gotobeds_app.engine import SLOT_HOURS, Choose, State, Terms, apply, counter, holds, when_of
from gotobeds_app.engine.counter.order import slot_beats
from gotobeds_app.engine.counter.terms import asking, offered
from gotobeds_app.services import shipped

LIB = shipped()
WORLD = LIB.world()
VISITS = {v.id: v for v in LIB.content.visits}
PLACED = {b: (d.day, slot) for d in LIB.content.days.played for slot, beats in d.beats.items() for b in beats}

# visit, the beat it makes up for and the result that lets it come, and a trust that holds its `when`
CASES = [
    ("wat_kit_again", "wat_kit_grow", "none", 0),
    ("abner_years_again", "abner_maud_years", "none", 0),
    ("wat_teaches_again", "wat_teaches_calling", "unmet", 60),
]


def at_counter(visit: str, missed: str, result: str, trust: int) -> State:
    """Its day's slot, every beat before `visit` behind the player, `visit` first to come."""
    day, slot = PLACED[visit]
    start = replace(State(seed=1, day=day, slot=slot, hours_left=SLOT_HOURS[slot], turn=0),
                    results=((missed, result),) if result != "unmet" else (), trust=(("wat", trust),) if trust else ())
    state = replace(start, beat=slot_beats(start, WORLD, day, slot).index(visit))
    assert holds(state, WORLD, when_of(WORLD, visit)) and counter(state, WORLD) == visit
    return state


@pytest.mark.parametrize(("visit", "missed", "result", "trust"), CASES)
def test_a_chosen_second_chance_stays_at_the_counter_until_its_price_is_answered(
        visit: str, missed: str, result: str, trust: int) -> None:
    state = at_counter(visit, missed, result, trust)
    pick = VISITS[visit].picks[0].outcome
    chosen = apply(state, Choose(visit, pick), WORLD)
    entry = asking(chosen, visit)
    if entry is None:
        assert counter(chosen, WORLD) != visit, "no price to ask: the visit has gone"
        return
    assert counter(chosen, WORLD) == visit, "a beat took the counter while the price was unanswered"
    answered = apply(chosen, Terms(visit, offered(chosen, WORLD, entry)[0].id), WORLD)
    assert asking(answered, visit) is None and counter(answered, WORLD) != visit
