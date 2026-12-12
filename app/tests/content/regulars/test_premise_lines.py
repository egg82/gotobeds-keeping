"""The premise lines on pool visits' news (`docs/story/village/almanac.md`, "Weeks 2 to 4"): each is said once a save, to the
visit its `when` names, in the order the story needs."""
import pytest

from gotobeds_app import engine
from gotobeds_app.engine.counter.order import counter
from gotobeds_app.services import shipped
from gotobeds_app.sim import play

LIB = shipped()
WORLD = LIB.world()
SNOW_WEEK = (17, 24)
"""The brown hen lays her first egg in the snow week and Ivy reports it at her next visit (`docs/story/village/ivy.md`,
"The brown hen (her ordinary thread) **[show]**"): so on a day of her visits from the week's first day to her first visit
after it."""


def days_said(seed: int, player: str) -> tuple[dict[str, int], list[int]]:
    """The game day each once-limited line was first written to `State.said`, and the days one of Ivy's visits stood at the
    counter, over a run to day 40."""
    run = play(LIB, seed, player, 40, checked=False)
    state, found, ivy = engine.new_game(seed, WORLD), dict[str, int](), list[int]()
    for command in run.log:
        state = engine.apply(state, command, WORLD)
        for _, line, _ in state.said:
            found.setdefault(line, state.day)
        at = counter(state, WORLD)
        if at in LIB.content.visit_by_id and LIB.content.visit_by_id[at].villager == "ivy" and state.day not in ivy:
            ivy.append(state.day)
    return found, ivy


@pytest.mark.parametrize("player", ["diligent", "obliging"])
@pytest.mark.parametrize("seed", [1, 2, 3])
def test_the_lines_land_once_in_their_order(seed: int, player: str) -> None:
    said, ivy = days_said(seed, player)
    assert said["hob_sour_milk"] == 9 and said["hob_rake_tease"] == 19
    first_after = next(d for d in ivy if d > SNOW_WEEK[1])
    assert said["ivy_brown_hen"] in ivy and SNOW_WEEK[0] <= said["ivy_brown_hen"] <= first_after
    assert said["hob_mare_asked"] >= said["ivy_brown_hen"]
