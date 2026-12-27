"""The winter's two vignettes in the line for days passed (docs/decisions/days.md, "Every played day is worth playing"):
each is said beside the feasts only when its fixed day is among the days passed, and when one is said the chalk's
fragment is not."""

from tests.api.days.test_days_passed import MET, PASSED, count, frag, later, said

PIGS, SKATERS = (next(v.line for v in PASSED.vignettes if v.day == d) for d in (293, 316))
WINTER = 285
"""The first day the skip after Martinmas passes."""


def test_the_shortest_winter_skip_carries_the_pigs_and_a_longer_one_the_skaters_too() -> None:
    assert said(range(WINTER, WINTER + 17), met=MET) == later(count("days", 17), frag(PIGS))
    both = said(range(WINTER, WINTER + 42), met=MET)
    assert both == later(count("month_over"), [frag(PIGS), frag(SKATERS)])


def test_a_pass_that_misses_the_days_says_neither() -> None:
    assert frag(PIGS) not in said(range(WINTER, WINTER + 7), met=MET)
    assert frag(SKATERS) not in said(range(WINTER, WINTER + 17), met=MET)
