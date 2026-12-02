"""The Sent home ending in the shipped content: at closing on the ending day Lettice fills the two cups and the shopkeeper
drinks the second, forgetting Ebba; on a foggy morning after the new year a woman who knows every jar comes in, the
blank labels are written back in, the colouring and the patron at the door are read, and the last scene puts the kettle
on."""
from dataclasses import replace

import pytest

from gotobeds_app.engine import EndSlot, Next, Reached, Slot, State, apply, counter, preview_end_slot
from gotobeds_app.content.forgettings.cases import HearthForgetting
from gotobeds_app.engine.passing.beat_state import comes
from tests.ending_contract.shipped_walk import shipped_world, walk

ENDING_DAY, FOGGY = 284, 302
"""The ending day, Thursday 12 November; Monday 30 November."""


def _in(colouring: str = "light", door: str = "abner", results: tuple[tuple[str, str], ...] = ()) -> State:
    """The walked save with Sent home fixed on it, coloured so, with `door` at the door."""
    state = walk()
    return replace(state, ending=Reached("sent_home", "patron", colouring, door, ("lettice", "abner")),
                   results=(*state.results, *results))


def _seen(state: State, until: int = FOGGY) -> list[tuple[int, Slot, str]]:
    """Every beat seen from `state` to the end of day `until`, with its day and slot."""
    w, seen = shipped_world(), list[tuple[int, Slot, str]]()
    while state.day <= until:
        beat = counter(state, w)
        if beat is not None:
            seen.append((state.day, state.slot, beat))
        state = apply(state, EndSlot() if beat is None else Next(), w)
    return seen


def _on(state: State, day: int) -> list[str]:
    return [b for d, _, b in _seen(state) if d == day]


def test_the_cups_are_drunk_at_closing_on_the_ending_day_and_the_next_scene_is_the_foggy_morning():
    seen = [(d, s, b) for d, s, b in _seen(_in()) if b.startswith("sent_")]
    assert seen[:3] == [(ENDING_DAY, Slot.AFTERNOON, b) for b in ("sent_cups", "sent_lettice_remembers", "sent_drink")]
    assert seen[3] == (FOGGY, Slot.MORNING, "sent_stranger")


@pytest.mark.parametrize(("result", "clause"), [((), "sent_lettice_remembers"),
                                                ((("lettice_forget", "brother_burnt"),), "sent_lettice_forgot")])
@pytest.mark.parametrize("colouring", ["memories", "light"])
def test_lettice_says_what_became_of_her_own_forgetting_over_the_cups_in_every_version(
        result: tuple[tuple[str, str], ...], clause: str, colouring: str):
    cups = [b for b in _on(_in(colouring, results=result), ENDING_DAY) if b.startswith("sent_")]
    assert cups == ["sent_cups", clause, "sent_drink"]


def _forget_results() -> list[str]:
    """Every result the shipped `lettice_forget` can be left standing at the ending: each forgetting's outcome, each
    other outcome's id, and an ask's "declined", "none" (lapsed) and "left" (let go unanswered)."""
    w = shipped_world()
    v = next(v for v in w.content.visits if v.id == "lettice_forget")
    found = list[str]()
    for key, reply in v.on_outcome.items():
        assert reply.works is None and reply.releases is None and reply.calls is None, f"{key} unread"
        if reply.forgets is None:
            found.append(key)
            continue
        burnt = w.forgettings[reply.forgets]
        assert isinstance(burnt, HearthForgetting), key
        found += burnt.case.outcomes.values()
    assert v.kind == "ask" and v.when is None and found
    return [*found, "declined", "none", "left"]


def test_exactly_one_clause_for_lettice_s_forgetting_shows_for_every_result_it_can_leave():
    w, clauses = shipped_world(), ["sent_lettice_forgot", "sent_lettice_remembers"]
    for result in _forget_results():
        state = _in("years", results=(("lettice_forget", result),))
        wanted = "sent_lettice_forgot" if result == "brother_burnt" else "sent_lettice_remembers"
        assert [c for c in clauses if comes(state, w, c)] == [wanted], result


@pytest.mark.parametrize(("colouring", "first", "kept"), [("memories", [], ["sent_labels", "sent_label_kept"]),
                                                          ("years", [], ["sent_years", "sent_labels", "sent_label_kept"]),
                                                          ("sleep", ["sent_sleep"], ["sent_labels", "sent_label_kept"]),
                                                          ("light", [], ["sent_labels", "sent_light"])])
def test_the_foggy_morning_writes_the_labels_back_in_whatever_was_spent_and_ends_at_the_kettle(
        colouring: str, first: list[str], kept: list[str]):
    assert _on(_in(colouring), FOGGY) == [*first, "sent_stranger", *kept, "sent_door_abner", "sent_kettle"]


@pytest.mark.parametrize("door", ["bryony", "wat", "abner"])
def test_the_second_patron_comes_by_before_the_last_scene(door: str):
    assert _on(_in("years", door), FOGGY)[-2:] == [f"sent_door_{door}", "sent_kettle"]


def test_another_ending_shows_none_of_it():
    ours = {s.id for s in shipped_world().content.scenes
            if s.when is not None and any(c.ending == "sent_home" for c in s.when.conditions)}
    assert "sent_drink" in ours and not ours & {b for _, _, b in _seen(walk())}


@pytest.mark.parametrize(("ending", "lands"), [(Reached("nine_nights", "patron", "light", "wat", ("bryony",)), 408),
                                               (Reached("honest_prices", "patron", "light", "abner", ("wat",)), 327)])
def test_the_foggy_morning_stops_no_other_ending_s_skip(ending: Reached, lands: int):
    w, state = shipped_world(), replace(walk(), ending=ending)
    while counter(state, w) is not None or preview_end_slot(state, w).arrives.day == state.day:
        state = apply(state, EndSlot() if counter(state, w) is None else Next(), w)
    preview = preview_end_slot(state, w)
    assert state.day == ENDING_DAY and preview.arrives.day == lands
    assert [d.day for d in preview.skipped] == list(range(ENDING_DAY + 1, lands)), "one skip, past every other ending's day"
