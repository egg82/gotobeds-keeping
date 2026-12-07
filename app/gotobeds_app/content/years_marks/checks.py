"""The shop's lines for the years crossing a band (`engine/content/kinds/years_marks.py`):

- `unknown_state` at `years_marks.<key>`: the key is not a band of `YEARS_BANDS` but the first.
- `missing_band` at `years_marks`: a band with no line, so a payment could cross it unmarked (nothing when content has no
  `years_marks` at all).
- `unknown_id` at `years_marks.<band>`: no such line; `not_shop`: the line is not in the shop's voice."""

from collections.abc import Iterator

from ...engine import YEARS_BANDS, Content
from ..problem import Problem

BANDS = tuple(band for band, fewest in YEARS_BANDS if fewest > 0)
"""The bands a payment of years can take the shopkeeper into."""


def marks_lines(content: Content) -> list[tuple[str, str]]:
    """Every line as (where, line id)."""
    return [(f"years_marks.{k}", x) for k, x in (content.years_marks or {}).items()]


def check_years_marks(content: Content) -> Iterator[Problem]:
    if content.years_marks is None:
        return
    speakers = {x.id: x.speaker for x in content.lines}
    yield from (Problem(f"years_marks.{k}", "unknown_state") for k in content.years_marks if k not in BANDS)
    yield from (Problem("years_marks", "missing_band", (b,)) for b in BANDS if b not in content.years_marks)
    for where, line in marks_lines(content):
        if line not in speakers:
            yield Problem(where, "unknown_id")
        elif speakers[line] != "shop":
            yield Problem(where, "not_shop")
