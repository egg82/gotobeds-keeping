"""The day 1 and 2 play test (docs/decisions.md, "Every mechanic is pointed at once, the first time it is needed"): with
the switch on, every step of the first days arrives, none while someone is at the counter (so none interrupts a visit
or a guided First), and introducing costs no game hours and no readout minutes."""
import pytest

from gotobeds_app.engine import Command, Introduce, State, apply, counter, new_game
from gotobeds_app.sim.branches.introduced import PLAYERS
from gotobeds_app.sim.readout import MINUTES, beat_kind
from gotobeds_app.sim.run import play
from tests.sim_contract.lib import library

DAY_THREE = 3
FIRST_DAYS = {
    "introduced_diligent": ["slot_passes", "grimoire", "wall_notes", "calendar", "window"],
    "introduced_obliging": ["slot_passes", "wall_notes", "grimoire", "calendar"],
}
"""The steps each player meets on days 1 and 2, one to a quiet moment, in order: the slot passing comes first on the
first done slot; the obliging player's afternoon passes on its own, so it has one moment fewer."""


def _walk(player: str) -> list[tuple[State, Command, State]]:
    lib = library()
    world = lib.world()
    run = play(lib, 1, player, DAY_THREE, using=PLAYERS[player], checked=False)
    state, steps = new_game(1, world), list[tuple[State, Command, State]]()
    for command in run.log:
        after = apply(state, command, world)
        steps.append((state, command, after))
        state = after
    return steps


@pytest.mark.parametrize("player", sorted(FIRST_DAYS))
def test_every_step_of_the_first_days_arrives_none_at_a_visit_and_none_costs_time(player: str):
    world = library().world()
    introduced = [(before, after) for before, command, after in _walk(player) if isinstance(command, Introduce)]
    assert [after.introduced[-1][0] for _, after in introduced] == FIRST_DAYS[player]
    assert all(counter(before, world) is None for before, _ in introduced)
    assert all((a.day, a.slot, a.hours_left) == (b.day, b.slot, b.hours_left) for b, a in introduced)
    slots = [(b.day, b.slot) for b, _ in introduced]
    assert len(slots) == len(set(slots)), "one step to a quiet moment"


def test_the_readout_prices_an_introduction_at_nothing():
    before, command, after = next(s for s in _walk("introduced_diligent") if isinstance(s[1], Introduce))
    assert MINUTES[beat_kind(command, before, after)] == 0
