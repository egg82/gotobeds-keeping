"""An arrival reads right whichever beat it comes before. When Wilf's or Abner's first visit is passed before it reaches
the counter, they arrive at a later beat, and the lines after the arrival must not contradict it. The lines are pinned as
read in play order, both when the first visit was passed and when it was met; the control puts back the wording that
contradicted the arrival and shows the pin catches it."""
from dataclasses import replace

from gotobeds_app.api.counter_views import counter_view
from gotobeds_app.engine import Slot, State, World, new_game
from gotobeds_app.services import shipped

WILF_ON_STEP = ("Wilf Saberton is at the door with his sleeves wet to the elbow.",
                "I bet you a penny I can tell what's in every jar on that shelf without reading the labels.",
                "Wilf is on the step after dark with his pail and a little brown bottle. You know the bottle. Ebba made up "
                "those sleeping drops for his mother, the last winter Ebba was here.")
ABNER_ON_STEP = ("Abner Thew wipes his boots on the step, twice over, before he looks up at you.",
                 "I'm sorry, are you open? I can come back later if you're not.",
                 "Abner knocks on the open door and waits on the step beside Maud until you call him in. He used to walk "
                 "straight in.")


def _wilf_passed(w: World) -> State:
    """Day two's night, with Wilf's eel trade on day one passed before it reached the counter."""
    return replace(new_game(1, w), day=2, slot=Slot.NIGHT, hours_left=4, results=(("wilf_eels", "left"),), passed=("wilf_eels",))


def _abner_passed(w: World) -> State:
    """Abner's next visit, his trust wary, with his first visit (making Maud sleep) passed before it reached the counter."""
    return replace(new_game(1, w), day=125, slot=Slot.MORNING, hours_left=4, results=(("abner_maud_sleep", "none"),),
                   passed=("abner_maud_sleep",), trust=(("abner", -1),))


def _read(state: State, w: World, n: int) -> tuple[str, ...]:
    view = counter_view(state, w)
    assert view is not None
    return tuple("".join(s.text for s in ln.spans) for ln in view.lines[:n])


def _worded(w: World, line: str, text: str) -> World:
    lines = tuple(replace(x, spans=(replace(x.spans[0], text=text),)) if x.id == line else x for x in w.content.lines)
    return replace(w, content=replace(w.content, lines=lines))


def test_wilf_arriving_at_the_dare_is_on_the_step_in_both_orders() -> None:
    w = shipped().world()
    assert _read(_wilf_passed(w), w, 3) == WILF_ON_STEP
    met = replace(_wilf_passed(w), results=(("wilf_eels", "traded"),), passed=(), met=("wilf",))
    assert _read(met, w, 1) == WILF_ON_STEP[2:], "met on day one, he does not arrive again"


def test_abner_arriving_at_his_knock_waits_on_the_step_in_both_orders() -> None:
    w = shipped().world()
    assert _read(_abner_passed(w), w, 3) == ABNER_ON_STEP
    met = replace(_abner_passed(w), results=(("abner_maud_sleep", "abner_tonic"),), passed=(), met=("abner",))
    assert _read(met, w, 1) == ABNER_ON_STEP[2:]


def test_the_old_wording_is_caught() -> None:
    w = shipped().world()
    back = _worded(w, "wilf_dare_bottle", "Wilf is back on the step after dark with his pail and a little brown bottle. "
                   "You know the bottle: Ebba made up those sleeping drops for his mother the winter before she went.")
    assert _read(_wilf_passed(back), back, 3) != WILF_ON_STEP
    walked_in = _worded(w, "abner_arrives", "Abner Thew comes in and shuts the door behind him as gently as if somebody were asleep.")
    assert _read(_abner_passed(walked_in), walked_in, 3) != ABNER_ON_STEP
