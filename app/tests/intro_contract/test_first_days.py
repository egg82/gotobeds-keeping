"""The day 1 and 2 play test (docs/decisions.md, "Every mechanic is pointed at once, the first time it is needed"): with
the switch on, every step of the first days arrives, none while someone is at the counter (so none interrupts a visit
or a guided First), and introducing costs no game hours and no readout minutes."""
import pytest

from gotobeds_app.engine import Command, Introduce, Slot, State, apply, counter, new_game
from gotobeds_app.engine.content import AT_NEED
from gotobeds_app.sim.branches.introduced import PLAYERS
from gotobeds_app.sim.readout import MINUTES, beat_kind
from gotobeds_app.sim.run import play
from tests.sim_contract.lib import library

DAY_THREE = 3
FIRST_DAYS = {
    "introduced_diligent": ["wall_notes", "slot_passes", "grimoire", "waits", "calendar", "window"],
    "introduced_obliging": ["slot_passes", "wall_notes", "waits", "grimoire", "calendar"],
}
"""The steps each player meets on days 1 and 2, in order: a step for something needed now comes at once, and the bar's
controls, given ahead of need, one to a quiet moment no other step has used. The obliging player's first note is the
salt jar's want, that night, and its afternoon passes on its own."""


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
    by_id = {s.id: s for s in library().content.introductions}
    ahead = [(b.day, b.slot) for b, a in introduced if by_id[a.introduced[-1][0]].when not in AT_NEED]
    assert len(ahead) == len(set(ahead)), "a step ahead of need comes one to a quiet moment"
    firsts = {(b.day, b.slot): a.introduced[-1][0] for b, a in reversed(introduced)}
    assert all(firsts[slot] == a.introduced[-1][0] for slot in ahead for b, a in introduced if (b.day, b.slot) == slot
               and by_id[a.introduced[-1][0]].when not in AT_NEED), "and only where no step came before it"


def test_the_readout_prices_an_introduction_at_nothing():
    before, command, after = next(s for s in _walk("introduced_diligent") if isinstance(s[1], Introduce))
    assert MINUTES[beat_kind(command, before, after)] == 0


def test_making_the_salt_eels_for_their_want_uses_the_mortar_for_both_its_steps():
    """The diligent player never sees the mortar's night step (its second night went to the window), and making the eels
    on day 4 settles it: used, never shown."""
    lib = library()
    state = play(lib, 1, "introduced_diligent", 5, using=PLAYERS["introduced_diligent"], checked=False).state
    assert ("make_by_day", 4, Slot.MORNING, False) in state.introduced
    assert ("make_want", 4, Slot.MORNING, True) in state.introduced
