"""The rounds checker (`sim/story/rounds.py`) reads a pin as the draw has it: on its pin day it is no draw and is not
seen, and in another season it is an ordinary visit that takes its villager's turn."""
import pytest

from gotobeds_app.sim.story.rounds import Rounds
from tests.sim_contract.lib import library

PIN_DAY, PINNED, OTHER = 5, "ivy_hands_chilblains", "ivy_stomach_chill"


@pytest.mark.xfail(strict=True, reason="#1079: a pin is spent and seen in every season")
def test_the_pin_is_not_seen_on_its_day_and_takes_a_turn_in_another_season() -> None:
    world = library().world()
    rounds = Rounds()
    rounds.slot(world, "winter", PIN_DAY, [PINNED])
    assert PINNED not in rounds.seen and not rounds.came["winter"], "on its pin day the pin is no draw"
    thaw = next(d for d in range(PIN_DAY, 200)
                if d not in world.content.played_by_day and world.calendar.facts(d).season == "thaw")
    rounds.slot(world, "thaw", thaw, [PINNED])
    rounds.slot(world, "thaw", thaw, [OTHER])
    assert rounds.came["thaw"]["ivy"] == 2 and rounds.jumped == 1, "Ivy twice before anyone else is a jump"
