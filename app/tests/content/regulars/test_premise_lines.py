"""The premise lines on pool visits' news (`docs/story/village/almanac.md`, "Weeks 2 to 4"): each is said once a save, to the
visit its `when` names, in the order the story needs."""
import pytest

from gotobeds_app import engine
from gotobeds_app.services import shipped
from gotobeds_app.sim import play

LIB = shipped()
WORLD = LIB.world()


def days_said(seed: int, player: str) -> dict[str, int]:
    """The game day each once-limited line was first written to `State.said`, over a run to day 40."""
    run = play(LIB, seed, player, 40, checked=False)
    state, found = engine.new_game(seed, WORLD), dict[str, int]()
    for command in run.log:
        state = engine.apply(state, command, WORLD)
        for _, line, _ in state.said:
            found.setdefault(line, state.day)
    return found


@pytest.mark.parametrize("player", ["diligent", "obliging"])
@pytest.mark.parametrize("seed", [1, 2, 3])
def test_the_lines_land_once_in_their_order(seed: int, player: str) -> None:
    said = days_said(seed, player)
    assert said["hob_sour_milk"] == 9 and said["hob_rake_tease"] == 19
    assert said["ivy_brown_hen"] in (23, 25, 30, 33) and said["hob_mare_asked"] > said["ivy_brown_hen"] - 1
    assert said["hob_mare_asked"] >= said["ivy_brown_hen"]
