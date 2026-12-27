"""A state on the day of a later forgetting, once Lettice's brother was burnt."""
from dataclasses import replace
from typing import Any

from gotobeds_app.engine import SLOT_HOURS, Slot, State
from tests.content.at_counter import morning

BURNT = (("lettice_forget", "brother_burnt"),)


def at(day: int, slot: Slot = Slot.AFTERNOON, **fields: Any) -> State:
    return replace(morning(day, **fields), slot=slot, hours_left=SLOT_HOURS[slot])


WILF = (("agnes_walks_home", "seen"), ("wilf_eels", "traded"))
