"""An older ordinary ending with lines left is read when the newer one's lines are all said (docs/decisions/counter.md,
"An ordinary customer let down is echoed"): Hob turned away on day 100 and a promise of his lapsing on day 101 share a
window, both lapse lines have shown, and his `left` echo still has its second and third lines. A planted state on the
window's first day, since walking there costs a year."""
import pytest

from gotobeds_app.engine import EndSlot, Next, Slot, State, apply, counter, new_game
from gotobeds_app.engine.counter.lapsing.pool_echo import QUIET, pool_state, window
from gotobeds_app.engine.state import replace
from gotobeds_app.services import shipped

WORLD = shipped().world()
POOL = WORLD.content.customers
assert POOL is not None and POOL.echoes is not None
RULE = POOL.echoes
LEFT, LAPSED = "hob_cough_dry", "hob_stomach_chill"
SAID = ("echo_hob_left_1", "echo_hob_pool_lapsed_1", "echo_hob_pool_lapsed_2")


def _beats(state: State) -> list[str]:
    day, out = state.day, list[str]()
    while state.day == day and state.slot is not Slot.NIGHT:
        beat = counter(state, WORLD)
        out += [beat] if beat else []
        state = apply(state, Next() if beat else EndSlot(), WORLD)
    return out


def _planted(said: tuple[str, ...]) -> State:
    day = window(WORLD, 100, RULE, LEFT)[0]
    assert day in window(WORLD, 101, RULE, LAPSED)
    return replace(new_game(6, WORLD), day=day, slot=Slot.MORNING, let_down=((LEFT, "left", 100), (LAPSED, "none", 101)),
                   pool_echoes=tuple((s, 20) for s in said), results=tuple((s, "seen") for s in said))


@pytest.mark.xfail(strict=True, reason="#1112: the newer ending hides the older one")
def test_the_older_ending_with_lines_left_is_echoed() -> None:
    state = _planted(SAID)
    assert pool_state(state, WORLD, "hob") == "left"
    assert "echo_hob_left_2" in _beats(state)


def test_the_newer_ending_reads_while_it_has_a_line_left() -> None:
    """The control: with a lapse line unsaid the newer ending still reads first, so the test above can fail."""
    state = _planted(SAID[:2])
    assert pool_state(state, WORLD, "hob") == "none"
    assert "echo_hob_pool_lapsed_2" in _beats(state)


@pytest.mark.xfail(strict=True, reason="#1112: the newer ending hides the older one")
def test_nothing_reads_once_every_line_is_said() -> None:
    state = _planted((*SAID, "echo_hob_left_2", "echo_hob_left_3"))
    assert pool_state(state, WORLD, "hob") == QUIET
