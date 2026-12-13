"""A scene or visit is a mark when its `when` reads trust, way or years as some of their states, as a news line is
(`content/marks`, `is_mark`): a planted scene gated on each kind counts, one gated on all the states or on none of
these kinds does not."""
from dataclasses import replace

import pytest

from gotobeds_app.content import Library
from gotobeds_app.content.marks import mark_beats
from gotobeds_app.engine import BANDS, WAY_STATES, YEARS_BANDS, YEARS_LEFT, When
from gotobeds_app.services import shipped

SPENT = tuple(band for band, _ in YEARS_BANDS)
SOME = {
    "trust": When(None, BANDS[:1], trust="bryony"),
    "way": When(None, WAY_STATES[1:], way="bryony"),
    "years spent": When(None, SPENT[1:], years="spent"),
    "years left": When(None, YEARS_LEFT[:1], years="left"),
}
ALL = {
    "trust": When(None, BANDS, trust="bryony"),
    "way": When(None, WAY_STATES, way="bryony"),
    "years spent": When(None, SPENT, years="spent"),
    "years left": When(None, YEARS_LEFT, years="left"),
}


def _plant(library: Library, when: When | None) -> tuple[Library, str]:
    """`library` with the first scene that is no mark gated on `when`."""
    marks = mark_beats(library)
    scene = next(s for s in library.content.scenes if s.id not in marks)
    scenes = tuple(replace(s, when=when) if s.id == scene.id else s for s in library.content.scenes)
    return replace(library, content=replace(library.content, scenes=scenes)), scene.id


@pytest.mark.parametrize("kind", SOME)
def test_a_scene_gated_on_some_of_a_readings_states_is_a_mark(kind: str) -> None:
    library, scene = _plant(shipped(), SOME[kind])
    assert scene in mark_beats(library)


@pytest.mark.parametrize("kind", ALL)
def test_a_scene_gated_on_every_state_of_a_reading_is_no_mark(kind: str) -> None:
    library, scene = _plant(shipped(), ALL[kind])
    assert scene not in mark_beats(library)


def test_a_scene_gated_on_nothing_these_kinds_read_is_no_mark() -> None:
    control = When(None, ("kept",), ending="wedding")
    library, scene = _plant(shipped(), control)
    assert scene not in mark_beats(library)
