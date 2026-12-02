"""An ending whose scenes aren't written yet shows one plain card on its ending day (`engine/endings/after.py`,
`has_scenes`), which a content check retires once the scenes land (`content/endings/checks.py`)."""
from dataclasses import replace

from gotobeds_app.content.endings.checks import check_endings
from gotobeds_app.engine import (Content, EndSlot, Next, Reached, Scene, Slot, When, apply, counter, endings_from_data,
                                 has_scenes)
from tests.ending_contract.build import BARE, DAY, world
from tests.ending_contract.test_content import placed_on
from tests.ending_contract.shipped_walk import shipped_world, walk

W = world()
CONTENT = W.content
assert CONTENT.endings is not None
BY_ID = {e.id: e for e in CONTENT.endings.endings}


def _problems(content: Content) -> list[tuple[str, str]]:
    return [(p.where, p.reason) for p in check_endings(replace(content, days=placed_on(DAY)), W.calendar)]


def test_an_ending_has_scenes_when_a_beat_names_it_and_the_card_is_no_such_beat():
    named = Scene("n", (), (), "draft", when=When(None, ("few",), ending="shop"))
    door = Scene("d", (), (), "draft", when=When(None, ("b",), door="a_own"))
    content = replace(CONTENT, scenes=(*CONTENT.scenes, named, door))
    assert [has_scenes(content, BY_ID[i]) for i in ("shop", "a_own", "thin")] == [True, True, False]
    assert not has_scenes(CONTENT, BY_ID["shop"])


def test_an_ending_without_scenes_needs_a_card_and_one_with_scenes_must_not_ship_it():
    assert _problems(CONTENT) == []
    bare = replace(CONTENT, endings=endings_from_data(BARE))
    assert ("endings.endings[0]", "missing_card") in _problems(bare)
    scene = Scene("n", (), (), "draft", when=When(None, ("few",), ending="shop"))
    assert _problems(replace(CONTENT, scenes=(*CONTENT.scenes, scene))) == [("endings.endings[6].card", "card_not_needed")]
    gated = Scene("card", (), (), "draft", when=When(None, ("few",), ending="thin"))
    assert ("endings.endings[0].card", "card_has_when") in _problems(replace(CONTENT, scenes=(gated,)))
    assert ("endings.endings[0].card", "unknown_id") in _problems(replace(CONTENT, scenes=()))


def test_the_shipped_endings_ship_a_card_exactly_where_no_scene_is_written():
    content = shipped_world().content
    assert content.endings is not None
    lacking = {e.id for e in content.endings.endings if not has_scenes(content, e)}
    assert lacking == {e.id for e in content.endings.endings if e.card is not None} != set()
    assert "the_broker" in lacking and "the_shop" not in lacking and "into_the_marsh" not in lacking


def _shown(ending_id: str, kind: str, until: int, content: Content | None = None) -> list[tuple[int, Slot, str]]:
    """Every card that comes to a save with `ending_id` fixed, walked from the ending day to day `until`."""
    w = shipped_world()
    w = w if content is None else replace(w, content=content)
    state = replace(walk(), ending=Reached(ending_id, kind, "none", None, ()))
    out: list[tuple[int, Slot, str]] = []
    while state.day < until:
        beat = counter(state, w)
        if beat is not None and beat.startswith("card_"):
            out.append((state.day, state.slot, beat))
        state = apply(state, Next() if beat else EndSlot(), w)
    return out


def test_an_ending_without_scenes_ends_its_day_on_a_card_naming_it_and_no_other_day_has_one():
    assert _shown("the_broker", "mix", 300) == [(284, Slot.AFTERNOON, "card_the_broker")]
    line = next(x for x in shipped_world().content.lines if x.id == "card_the_broker")
    assert "The broker" in line.spans[0].text and "aren't written yet" in line.spans[0].text


def test_a_card_left_on_an_ending_with_scenes_is_never_shown():
    content = shipped_world().content
    assert content.endings is not None
    shop = content.endings.of_kind("shop")
    assert shop is not None
    swapped = tuple(replace(shop, card="card_the_broker") if e.id == shop.id else e for e in content.endings.endings)
    stale = replace(content, endings=replace(content.endings, endings=swapped))
    assert _shown("the_shop", "shop", 300, stale) == []
