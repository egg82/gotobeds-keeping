"""The morning after Martinmas opens on one shop line for every ending that jumps past it to a winter passage, and
for no other, ahead of the herald."""
import pytest

from gotobeds_app.engine import colours_of
from tests.ending_contract.shipped_walk import beats, fixed, shipped_world

_PASSED, _ENDINGS = shipped_world().content.days_passed, shipped_world().content.endings
assert _PASSED is not None and _ENDINGS is not None
JUMPS = {p.ending: p.herald for p in _PASSED.passages if p.ending != "spread_thin"}
CASES = [(e.id, e.kind, c) for e in _ENDINGS.endings for c in colours_of(e.kind)]


@pytest.mark.parametrize(("ending", "kind", "colouring"), CASES)
def test_the_line_opens_the_morning_for_the_seven_and_for_no_other(ending: str, kind: str, colouring: str):
    seen = beats(fixed(ending, kind, colouring))
    if ending in JUMPS:
        assert seen[0] == f"martinmas_over_{ending}", seen
    else:
        assert not any(b.startswith("martinmas_over") for b in seen), seen
    herald = JUMPS.get(ending)
    if herald in seen:
        assert seen.index(herald) == 1
