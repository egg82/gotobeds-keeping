"""Test worlds for the chapter skip: the visits contract's content with one played day marked as an arc's end."""
from collections.abc import Sequence

from gotobeds_app.engine import World, content_from_data

from tests.visits_contract import build as b

LINE = "l_out"
"""The skip line the arc-ending day names (a shop line in the visits world)."""


def arc_world(played: Sequence[tuple[int, dict[str, list[str]]]], arc: int) -> World:
    """A world whose played days are `played`, the one on day `arc` ending an arc with `LINE` as its skip line."""
    data = b.content_data(played)
    for day in data["days"]["played"]:
        if day["day"] == arc:
            day.update(ends_arc=True, skip_line=LINE)
    return World(b.calendar(), content_from_data(data), b.cases())


def quiet() -> World:
    """Day 1 ends an arc with nothing that opens a commission; day 5 is the next played day."""
    return arc_world(((1, b.day_of(["s_one"])), (5, b.day_of(["s_two"]))), 1)
