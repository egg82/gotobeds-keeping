"""The End control's landing is the engine's own: along a sim run, at every state, `end_lands` names the slot and day an
`end_slot` then reaches, and says it passes more than the next slot exactly when it does."""
from gotobeds_app import engine
from gotobeds_app.api.views.end_slot import end_lands_view
from gotobeds_app.sim import play
from gotobeds_app.sim.run import new_game
from tests.sim_contract.lib import library

SEED, DAYS = 4, 30
SLOTS = ["morning", "afternoon", "night"]


def test_end_lands_names_where_end_slot_lands_and_whether_it_passes_more_than_the_next_slot() -> None:
    world = library().world()
    state = new_game(SEED, world)
    past, next_slot, seen = 0, 0, 0
    for command in play(library(), SEED, "diligent", DAYS, checked=False).log:
        seen += 1
        if engine.guided_open(state, world) is not None:  # End is inert there: the engine refuses it
            state = engine.apply(state, command, world)
            continue
        lands = end_lands_view(state, world)
        after = engine.apply(state, engine.EndSlot(), world)
        assert (lands.slot, lands.day.day) == (after.slot.value, after.day), f"command {seen}"
        i = SLOTS.index(state.slot.value)
        following = (SLOTS[i + 1], state.day) if i + 1 < len(SLOTS) else (SLOTS[0], state.day + 1)
        assert lands.past_next == ((after.slot.value, after.day) != following), f"command {seen}"
        past += lands.past_next
        next_slot += not lands.past_next
        state = engine.apply(state, command, world)
    assert past >= 3 and next_slot >= 3, (past, next_slot)
