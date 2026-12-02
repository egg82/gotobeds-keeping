"""Sent home writes the forgetting into the save as its own scenes' steps: the second cup blanks every label and the
shopkeeper forgets Ebba, the woman on the foggy morning writes the blank labels back in, and the label kept back
stays, in the light version in the shopkeeper's own hand. The simulator's freeze takes exactly those writes, from the
fixed ending's own scenes, and nothing else; a step on a scene keyed on no ending is refused."""
from dataclasses import replace

import pytest

from gotobeds_app.content.endings.checks import check_endings
from gotobeds_app.engine import EndSlot, Next, Reached, Scene, State, When, apply, counter
from gotobeds_app.sim.story.endings import changed_after
from tests.ending_contract.shipped_walk import shipped_world, walk

ENDING_DAY, FOGGY = 284, 302


def _in(colouring: str, forgotten: tuple[str, ...] = ()) -> State:
    state = walk()
    return replace(state, ending=Reached("sent_home", "patron", colouring, "abner", ("lettice",)), forgotten=forgotten)


def _after(state: State, beat: str) -> State:
    """`state` played on until `beat` has been seen."""
    w = shipped_world()
    while (state.results[-1][0] if state.results else None) != beat:
        state = apply(state, EndSlot() if counter(state, w) is None else Next(), w)
    return state


def test_the_second_cup_blanks_every_label_and_forgets_ebba_with_no_working_done():
    w, state = shipped_world(), _in("memories", forgotten=("salt_eel",))
    drunk = _after(state, "sent_drink")
    assert (drunk.day, drunk.forgot_ebba, drunk.kept_label) == (ENDING_DAY, True, None)
    assert sorted(drunk.forgotten) == sorted(r.id for r in w.content.recipes), "each label once, the old blank kept"
    assert drunk.workings == state.workings and not _after(state, "sent_cups").forgot_ebba


@pytest.mark.parametrize(("colouring", "kept"), [("memories", "blank"), ("years", "blank"), ("sleep", "blank"),
                                                 ("light", "her_name")])
def test_the_blank_labels_are_written_back_in_and_the_label_kept_back_stays(colouring: str, kept: str):
    written = _after(_in(colouring), "sent_labels")
    assert (written.day, written.forgotten, written.kept_label, written.forgot_ebba) == (FOGGY, (), None, True)
    end = _after(written, "sent_kettle")
    assert (end.forgotten, end.kept_label, end.forgot_ebba) == ((), kept, True)


def test_the_freeze_takes_the_ending_s_own_steps_and_nothing_more():
    w, state = shipped_world(), _after(_in("light"), "sent_lettice_remembers")
    drunk = apply(state, Next(), w)
    assert drunk.results[-1] == ("sent_drink", "seen") and changed_after(state, drunk, w) == []
    assert changed_after(state, replace(drunk, forgotten=drunk.forgotten[1:]), w) == ["forgotten"]
    assert changed_after(state, replace(drunk, kept_label="blank"), w) == ["kept_label"]
    other = replace(state, ending=Reached("the_shop", "shop", "few", None, ("bryony",)))
    assert changed_after(other, replace(drunk, ending=other.ending), w) == ["forgotten", "forgot_ebba"], \
        "another ending's scene writes nothing"


def test_a_step_on_a_scene_keyed_on_no_ending_is_refused():
    w = shipped_world()
    loose = Scene("loose", (), (), "draft", None, step="write_labels")
    keyed = Scene("keyed", (), (), "draft", When("lettice_offers_cups", ("seen",)), step="write_labels")
    content = replace(w.content, scenes=(*w.content.scenes, loose, keyed))
    n = len(w.content.scenes)
    assert [(p.where, p.reason) for p in check_endings(content, w.calendar)] == [
        (f"scenes[{n}].step", "step_unended"), (f"scenes[{n + 1}].step", "step_unended")]
    assert check_endings(w.content, w.calendar) == ()
