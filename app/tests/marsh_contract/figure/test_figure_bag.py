"""Ebba's back-step line is said in full on the day she has just moved to her post, and on the days between by the figure's
`again` bag, walked in order by how many times the scene has been recorded (#976; docs/decisions/marsh.md, "Ebba's back-step
line is held back for the day she arrives"). Day 6 is her arrival; the shipped bag is sized from the measured days it plays."""
from dataclasses import replace

import pytest

from gotobeds_app.engine import BACK_STEP, FAR_POST, Figure, State
from gotobeds_app.engine.content.error import ContentFormatError
from gotobeds_app.engine.content.kinds.figure import figure_from_data
from gotobeds_app.engine.marsh import figure as figure_module
from gotobeds_app.engine.marsh.written import item_lines
from tests.marsh_contract.test_figure import FIGURE, on, world
from tests.marsh_contract.test_figure_step import ARRIVES
from tests.sim_contract.lib import library

FULL = ("full",)
BAG = ("v1", "v2", "v3", "v4", "v5")
SEEN = ("at_step", "seen")
P95_PLUS_ONE = 37
"""The measured worst case: the pooled p95 of played days the line plays in a run (36, over the route and play policies' 30 seeds
each, `--reach`, plus the pace runs) and one more, so the last line repeats only past it."""


def _said(day: int, plays: int, bag: tuple[str, ...] = BAG) -> tuple[str, ...]:
    w = world(replace(FIGURE, again=bag))
    return item_lines(on(day, *ARRIVES, results=(SEEN,) * plays), w, "at_step", FULL, True)


def test_the_day_she_arrives_says_the_full_line() -> None:
    assert _said(6, 0) == FULL


def test_the_days_after_walk_the_bag_in_order_by_the_scene_s_recorded_plays_and_the_last_repeats_past_the_end() -> None:
    assert [_said(13, plays) for plays in range(1, 8)] == [("v1",), ("v2",), ("v3",), ("v4",), ("v5",), ("v5",), ("v5",)]


def test_the_line_comes_from_the_recorded_plays_and_never_from_the_day_or_a_roll() -> None:
    assert _said(8, 3) == _said(40, 3) == _said(200, 3) == ("v3",)
    other = (("something_else", "seen"),) * 4 + (SEEN,)
    w = world(replace(FIGURE, again=BAG))
    assert item_lines(on(9, *ARRIVES, results=other), w, "at_step", FULL, True) == ("v1",), "only this scene's rows count"


def test_a_figure_with_no_bag_says_the_scene_s_own_lines_every_day() -> None:
    assert _said(13, 3, bag=()) == FULL


def test_another_scene_is_left_as_it_was() -> None:
    w = world(replace(FIGURE, again=BAG))
    assert item_lines(on(13, *ARRIVES, results=(SEEN,) * 3), w, "placed", ("own",), True) == ("own",)


def test_a_change_of_place_says_the_full_line_again_and_the_bag_goes_on_from_the_plays_so_far(monkeypatch: pytest.MonkeyPatch) -> None:
    """Forced: she stands at the step from day 6, steps off on day 10 and is at the step again from day 12."""
    def posted(state: State, day: int) -> int:
        return BACK_STEP if day in (6, 7, 8, 9, 12, 13) else FAR_POST - 1

    monkeypatch.setattr(figure_module, "post_on", posted)
    w = world(replace(FIGURE, again=BAG))

    def said(day: int, plays: int) -> tuple[str, ...]:
        return item_lines(on(day, results=(SEEN,) * plays), w, "at_step", FULL, True)

    assert [said(6, 0), said(7, 1), said(8, 2), said(9, 3)] == [FULL, ("v1",), ("v2",), ("v3",)]
    assert said(12, 4) == FULL, "the day she comes back to the step"
    assert said(13, 5) == ("v5",), "the next day goes on in the bag, without a repeat"


def test_the_shipped_bag_gives_no_line_twice_inside_the_measured_worst_run_and_repeats_only_its_last_after() -> None:
    lib = library()
    figure = lib.world().content.figure
    assert figure is not None
    assert len(figure.again) >= P95_PLUS_ONE and len(set(figure.again)) == len(figure.again)
    texts = {x.id: x.text for x in lib.world().content.lines}
    seen = (figure.at_step, "seen")

    def day_of(plays: int) -> tuple[str, ...]:
        return item_lines(on(200, *ARRIVES, results=(seen,) * plays), lib.world(), figure.at_step, ("full",), True)

    walked = [day_of(plays)[0] for plays in range(1, P95_PLUS_ONE)]
    assert walked == list(figure.again[:P95_PLUS_ONE - 1]) and "full" not in walked
    assert day_of(len(figure.again) + 1) == day_of(len(figure.again) + 5) == (figure.again[-1],)
    assert all(texts[x] for x in figure.again)


def test_the_bag_is_content_that_says_so_in_the_format_and_an_empty_one_is_refused() -> None:
    base = {"at_step": "a", "passing": "p", "jar": "j", "source": "draft"}
    assert figure_from_data(base).again == ()
    assert figure_from_data({**base, "again": ["x", "y"]}).again == ("x", "y")
    with pytest.raises(ContentFormatError):
        figure_from_data({**base, "again": []})


def test_the_figure_data_type_still_builds_from_its_four_fields() -> None:
    assert Figure("at_step", "passing", "jar", "draft").again == ()
