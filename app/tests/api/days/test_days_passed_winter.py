"""The winter's two vignettes in the line for days passed (docs/decisions/days.md, "Every played day is worth playing"):
each is said beside the feasts only when its fixed day is among the days passed, and when one is said the chalk's
fragment is not."""
from dataclasses import replace

from gotobeds_app import engine
from gotobeds_app.api.views.days.passed import days_passed_line
from gotobeds_app.engine.content.kinds.days_passed import Vignette
from tests.api.days.test_days_passed import MET, PASSED, WORKED, WORLD, at, count, frag, later, said

PIGS, SKATERS = (next(v.line for v in PASSED.vignettes if v.day == d) for d in (293, 316))
WINTER = 285
"""The first day the skip after Martinmas passes."""


def test_the_shipped_vignettes_fall_on_their_days() -> None:
    assert [(v.day, v.line) for v in PASSED.vignettes] == [(293, PIGS), (316, SKATERS)]


def test_the_shortest_winter_skip_carries_the_pigs_and_a_longer_one_the_skaters_too() -> None:
    assert said(range(WINTER, WINTER + 17), met=MET) == later(count("days", 17), frag(PIGS))
    both = said(range(WINTER, WINTER + 42), met=MET)
    assert both == later(count("month_over"), [frag(PIGS), frag(SKATERS)])


def test_a_pass_that_misses_the_days_says_neither() -> None:
    assert frag(PIGS) not in said(range(WINTER, WINTER + 7), met=MET)
    assert frag(SKATERS) not in said(range(WINTER, WINTER + 17), met=MET)


def test_with_feasts_the_feast_and_the_vignettes_are_listed() -> None:
    text = said(range(WINTER, WINTER + 81), met=MET)
    feasts = frag(PASSED.feasts["two"], first="Christmas", last="Plough Monday")
    assert text == later(count("nearly_months", 3), [feasts, frag(PIGS), frag(SKATERS)])


def test_a_vignette_said_drops_the_chalk() -> None:
    planted = replace(PASSED, vignettes=(Vignette(13, PIGS),))
    world = replace(WORLD, content=replace(WORLD.content, days_passed=planted))
    after = replace(WORKED, day=15)
    line = days_passed_line(after, world, [engine.day_facts(after, world, d) for d in range(12, 15)], 3)
    assert line is not None and line.spans[0].text == later(count("days", 3), frag(PIGS))
    assert said(range(12, 15), WORKED) == later(count("days", 3), at("chalk", "still", range(12, 15), weekday="Saturday"))
