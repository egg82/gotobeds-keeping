"""The shop's last scene keeps a label of its own on the save, and the counter's view carries the words content gives
it, beside Ebba's blank ones; no other ending's save carries it."""
from dataclasses import replace

import pytest

from gotobeds_app.api.views.costs.costs import costs_view
from gotobeds_app.engine import EndSlot, Next, Reached, State, apply, counter
from gotobeds_app.engine.content.error import ContentFormatError
from gotobeds_app.engine.content.parse_visits import scene_from_data
from tests.ending_contract.shipped_walk import shipped_world, walk

LABEL = "shop_new_label_unmade"


def _seen(state: State) -> State:
    """`state` played on until the shop's label scene has been seen."""
    w = shipped_world()
    while (state.results[-1][0] if state.results else None) != LABEL:
        state = apply(state, EndSlot() if counter(state, w) is None else Next(), w)
    return state


def test_seeing_the_label_scene_keeps_its_label_and_the_view_shows_the_words_content_gives():
    w, before = shipped_world(), walk()
    assert before.kept_label is None and costs_view(before, w).kept_label is None
    after = _seen(before)
    assert after.kept_label == LABEL
    view = costs_view(after, w).kept_label
    assert view is not None and view.name == "Chest linctus"
    assert next(s.label for s in w.content.scenes if s.id == LABEL) == view.name


def test_the_label_sits_beside_every_label_still_blank():
    w = shipped_world()
    after = _seen(replace(walk(), forgotten=("salt_eel",)))
    assert after.forgotten == ("salt_eel",) and costs_view(after, w).memories_spent == 1


def test_a_save_in_another_ending_keeps_no_such_label():
    w = shipped_world()
    other = replace(walk(), ending=Reached("sent_home", "patron", "memories", "abner"))
    assert costs_view(other, w).kept_label is None


@pytest.mark.parametrize(("step", "label"), [("keep_label", None), ("write_labels", "Chest linctus")])
def test_a_label_goes_with_the_keep_label_step_and_no_other(step: str, label: str | None):
    data: dict[str, object] = {"id": "x", "cast": [], "lines": [], "source": "draft", "step": step}
    if label is not None:
        data["label"] = label
    with pytest.raises(ContentFormatError):
        scene_from_data(data)
    assert scene_from_data({**data, "step": "keep_label", "label": "A label"}).label == "A label"
