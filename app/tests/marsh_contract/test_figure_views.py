"""The skip and wait previews list Ebba at the back step among what passes, from the figure's `at_step` scene
(`marsh/figure.py`): the views carry its lines, keyed on the scene's id."""
from gotobeds_app import engine
from gotobeds_app.api.play_views import preview_view
from gotobeds_app.api.time_views import end_slot_view
from gotobeds_app.content import load_content

AT_STEP = "ebba_step_passing"


def _world_and_night() -> tuple[engine.World, engine.State]:
    """The shipped world and an empty-ledger night on an unplayed day with the next played day more than a day on, with
    Ebba already at the back step: the night's end skips."""
    lib = load_content()
    played = [d.day for d in lib.content.days.played]
    night = next(a + 1 for a, b in zip(played, played[1:]) if b - a >= 3)
    workings = tuple((0, "forgetting") for _ in range(14))
    state = engine.State(seed=0, day=night, slot=engine.Slot.NIGHT, hours_left=6, turn=0, workings=workings)
    return engine.World(lib.calendar, lib.content), state


def test_the_skip_preview_lists_her_among_what_passes() -> None:
    world, state = _world_and_night()
    assert engine.post_on(state, state.day) == engine.BACK_STEP
    view = end_slot_view(state, world)
    assert view.skipped, "a skip: the days after the night pass"
    assert [line.id for line in view.passing] == [AT_STEP]
    assert "".join(s.text for s in view.passing[0].spans) == "Ebba is at the back step."


def test_the_skip_preview_lists_nothing_while_she_is_far() -> None:
    world, state = _world_and_night()
    far = engine.State(seed=0, day=state.day, slot=engine.Slot.NIGHT, hours_left=6, turn=0)
    view = end_slot_view(far, world)
    assert view.skipped and view.passing == []


def test_the_wait_preview_carries_her_as_a_passing_line() -> None:
    world, state = _world_and_night()
    arrives = world.calendar.facts(state.day + 3)
    days = tuple(world.calendar.facts(d) for d in range(state.day, state.day + 3))
    wait = engine.WaitPreview("x", days, arrives, (), (AT_STEP,))
    assert [line.id for line in preview_view(wait, state, world).passing] == [AT_STEP]
    assert preview_view(engine.WaitPreview("x", days, arrives, ()), state, world).passing == []
