"""An ending whose scenes aren't written yet needs one plain card for its ending day (`engine/endings/after.py`,
`has_scenes`), which a content check retires once the scenes land (`content/endings/checks.py`)."""
from dataclasses import replace

from gotobeds_app.content.endings.checks import check_endings
from gotobeds_app.engine import Content, Scene, When, endings_from_data
from tests.ending_contract.build import BARE, DAY, world
from tests.ending_contract.test_content import placed_on

W = world()
CONTENT = W.content
assert CONTENT.endings is not None


def _problems(content: Content) -> list[tuple[str, str]]:
    return [(p.where, p.reason) for p in check_endings(replace(content, days=placed_on(DAY)), W.calendar)]


def test_an_ending_without_scenes_needs_a_card_and_one_with_scenes_must_not_ship_it():
    assert _problems(CONTENT) == []
    bare = replace(CONTENT, endings=endings_from_data(BARE))
    assert ("endings.endings[0]", "missing_card") in _problems(bare)
    scene = Scene("n", (), (), "draft", when=When(None, ("few",), ending="shop"))
    assert _problems(replace(CONTENT, scenes=(*CONTENT.scenes, scene))) == [("endings.endings[6].card", "card_not_needed")]
    gated = Scene("card", (), (), "draft", when=When(None, ("few",), ending="thin"))
    assert ("endings.endings[0].card", "card_has_when") in _problems(replace(CONTENT, scenes=(gated,)))
    assert ("endings.endings[0].card", "unknown_id") in _problems(replace(CONTENT, scenes=()))
