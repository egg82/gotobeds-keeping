"""A world for rings that slacken: the back room's world (`back_room_contract/build.py`: day 1 is Monday 2 February
2026, ring `r` falls due on 5 February, day 4, and holds for charms `("a", "b", "c")`) with ring `r` held by both the
patron and the regular, each visit's case answering `go` with `o_go` (concludes, meets neither, and the visit's villager
lets go of `r`), and a second played day, `LATER` (Thursday 12 February, the day after ring `r`'s last slack day),
whose morning holds a scene, so a night's end may skip to it and a wait may land on it."""
from dataclasses import replace
from typing import Any

from gotobeds_app.engine import SLOT_HOURS, EndSlot, Serve, Slot, State, World, apply, content_from_data, new_game
from tests.back_room_contract import build as back_room
from tests.visits_contract.build import calendar

RING = ("a", "b", "c")
LATER = 11
HOLDERS = ("pat", "reg")


class Case(back_room.Case):
    TABLE = {**back_room.Case.TABLE, "go": "o_go"}


def content_data(due: str = "02-05") -> dict[str, Any]:
    d = back_room.content_data()
    d["rings"][0] |= {"holders": list(HOLDERS), "due": due}
    for visit in d["visits"]:
        visit["on_outcome"]["o_go"] = {"meets": "neither", "line": "l", "lets_go": "r"}
    d["scenes"] = [{"id": "s_later", "cast": [], "lines": ["l"], "source": "draft"}]
    d["days"]["played"].append({"day": LATER, "morning": ["s_later"], "afternoon": [], "night": [], "source": "draft"})
    return d


def world(due: str = "02-05") -> World:
    return World(calendar(), content_from_data(content_data(due)), {"case": Case()}, {"k": back_room.Keeping()})


def hung_and_clear(w: World) -> State:
    """Day 1's morning with both visits served and concluded: ring `r` on the wall, the ledger empty."""
    s = apply(new_game(1, w), Serve("v_pat", "c1", "real"), w)
    return apply(s, Serve("v_reg", "c1", "real"), w)


def night_of(state: State, day: int) -> State:
    """`state` moved to the night of `day`, its hours full."""
    return replace(state, day=day, slot=Slot.NIGHT, hours_left=SLOT_HOURS[Slot.NIGHT], beat=0)


def end_night(state: State, w: World) -> State:
    assert state.slot is Slot.NIGHT
    return apply(state, EndSlot(), w)
