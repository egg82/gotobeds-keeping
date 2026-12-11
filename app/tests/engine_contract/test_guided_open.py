"""A guided visit at the counter holds the day: the engine refuses what the page never offers there (let it go, keep it
for later, end or wait out the slot), so the guided case is the first diagnosis served (docs/decisions/teaching.md,
"The server refuses what the page never offers on a guided First")."""
import pytest

from gotobeds_app import engine
from gotobeds_app.services import shipped

WORLD = shipped().world()
GUIDED = next(v.id for v in WORLD.content.visits if v.guided)


@pytest.fixture
def at_guided() -> engine.State:
    state = engine.new_game(1, WORLD)
    assert engine.counter(state, WORLD) == GUIDED
    return state


@pytest.mark.xfail(strict=True, reason="#817: the engine still accepts them")
@pytest.mark.parametrize("command", [engine.Decline(GUIDED), engine.Next(), engine.EndSlot(), engine.Wait(1),
                                      engine.WaitFor("carter")], ids=lambda c: type(c).__name__)
def test_the_guided_visit_at_the_counter_refuses_what_the_page_never_offers(at_guided: engine.State, command: engine.Command) -> None:
    with pytest.raises(engine.Refused) as refused:
        engine.apply(at_guided, command, WORLD)
    assert refused.value.reason == "guided_open"


def test_a_guided_visit_served_frees_the_day(at_guided: engine.State) -> None:
    after = engine.apply(at_guided, engine.Serve(GUIDED, "bryony_sleepless", "sleep_tea"), WORLD)
    assert engine.counter(after, WORLD) != GUIDED
    engine.apply(after, engine.EndSlot(), WORLD)
