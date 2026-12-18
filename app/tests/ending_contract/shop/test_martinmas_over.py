"""The morning after Martinmas opens on one shop line for every ending that jumps past it to a winter passage, and
for no other, ahead of the herald."""
import pytest

from gotobeds_app.engine import colours_of
from tests.ending_contract.shipped_walk import beats, fixed, shipped_world

_PASSED, _ENDINGS = shipped_world().content.days_passed, shipped_world().content.endings
assert _PASSED is not None and _ENDINGS is not None
JUMPS = {p.ending: p.herald for p in _PASSED.passages if p.ending != "spread_thin"}
CASES = [(e.id, e.kind, c) for e in _ENDINGS.endings for c in colours_of(e.kind)]
LINE = "Martinmas is over. What you've begun by now will have to do for the winter."


def test_seven_endings_jump_past_martinmas_and_the_other_four_do_not():
    assert len(JUMPS) == 7 and len({e for e, _, _ in CASES}) == 11
    assert not {"spread_thin", "the_shop", "into_the_marsh", "something_new"} & JUMPS.keys()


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


def test_the_line_is_the_shop_s_own_words_and_nothing_else_is_said():
    w = shipped_world()
    text = {ln.id: ln.text for ln in w.content.lines}
    scene = next(s for s in w.content.scenes if s.id == "martinmas_over_nine_nights")
    assert [text[i] for i in scene.lines] == [LINE]
