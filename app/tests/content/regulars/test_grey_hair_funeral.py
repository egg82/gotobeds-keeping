"""Bryony's grey-hair remark and Gran's funeral saying (design ruling on #1090): the plain remark while the cottage keeping
is unmet, the Gran-gone one if Gran is gone before any remark, and a second hair (`bryony_grey_hair_more`) after the
funeral if the plain one came first. Whichever way the years and the funeral fall, the funeral saying is said once."""
from dataclasses import replace

import pytest

from gotobeds_app import engine
from gotobeds_app.engine.passing.beat_state import holds
from gotobeds_app.services import shipped

LIB = shipped()
WORLD = LIB.world()
START = replace(engine.new_game(1, WORLD), workings=((1, "keeping"),))
GREY = ("bryony_grey_hair", "bryony_grey_hair_gran_gone", "bryony_grey_hair_more")
FUNERAL = {"bryony_grey_gran_gone", "bryony_grey_two_more"}
GONE = ("cottage_kept", "cottage_kept_latch", "declined", "left", "none", "owed")


def visits(cottages: tuple[str, ...], scenes: dict[str, engine.When | None] | None = None) -> list[str]:
    """The lines Bryony's grey-hair scenes say over visits made with the cottage keeping standing in each of `cottages`."""
    whens = scenes or {s: LIB.content.scene_by_id[s].when for s in GREY}
    results: tuple[tuple[str, str], ...] = ()
    said: list[str] = []
    for cottage in cottages:
        state = replace(START, results=(*results, *((("bryony_keep_cottage", cottage),) if cottage != "unmet" else ())))
        came = [s for s in GREY if holds(state, WORLD, whens[s])]
        results = (*results, *((s, "seen") for s in came))
        said += [line for s in came for line in LIB.content.scene_by_id[s].lines]
    return said


@pytest.mark.parametrize("gone", GONE)
def test_the_funeral_saying_comes_once_whether_the_first_hair_came_before_gran_went_or_after(gone: str) -> None:
    before = visits(("unmet", gone, gone))
    after = visits((gone, gone, gone))
    assert before == ["bryony_grey_hold_still", "bryony_grey_gran", "bryony_grey_another", "bryony_grey_two_more"]
    assert after == ["bryony_grey_hold_still", "bryony_grey_gran_gone"]
    assert [sum(line in FUNERAL for line in said) for said in (before, after)] == [1, 1]


def test_a_second_hair_that_does_not_wait_on_the_first_says_the_funeral_twice() -> None:
    whens = {s: LIB.content.scene_by_id[s].when for s in GREY}
    more = whens["bryony_grey_hair_more"]
    assert more is not None
    whens["bryony_grey_hair_more"] = replace(more, also=tuple(c for c in more.also if c.beat != "bryony_grey_hair"))
    assert sum(line in FUNERAL for line in visits(("declined",) * 3, whens)) == 2
