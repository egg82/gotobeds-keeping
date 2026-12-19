"""Bryony's page says she called off the wedding to Tom, written by the scene that shows it (`bryony_called_it_off`, or
`_late` for the second asking) and by nothing else: a wedding that went ahead leaves it unwritten, and no state writes it twice."""
from dataclasses import replace
from itertools import product

from gotobeds_app import engine
from gotobeds_app.content.when_checks import beat_states
from gotobeds_app.engine.passing.beat_state import holds
from gotobeds_app.services import shipped

LIB = shipped()
WORLD = LIB.world()
ENTRIES = {"bryony_called_it_off": "bryony_called_off", "bryony_called_it_off_late": "bryony_called_off_late"}
CALLED = {"bryony_tom_cough": {"bryony_told", "bryony_to_gran"}, "bryony_tom_again": {"bryony_told_again", "bryony_to_gran_again"}}


def _states(beat: str) -> list[str]:
    return sorted(beat_states(LIB.content, LIB.threadings, LIB.unthreadings, beat, LIB.callings, LIB.forgettings))


def _written(cough: str, again: str) -> list[str] | None:
    """The entries these results write; None for a pair the second visit's own `when` rules out."""
    state = replace(engine.new_game(1, WORLD), results=tuple((b, s) for b, s in (("bryony_tom_cough", cough), ("bryony_tom_again", again)) if s != "unmet"))
    if again != "unmet" and not holds(state, WORLD, LIB.content.visit_by_id["bryony_tom_again"].when):
        return None
    return [e for scene, e in ENTRIES.items() if holds(state, WORLD, LIB.content.scene_by_id[scene].when)]


def test_the_entries_wait_on_the_scenes_that_show_the_call_off() -> None:
    by_id = {e.id: e for e in LIB.content.grimoire.entries}
    for scene, entry in ENTRIES.items():
        assert by_id[entry].learned == engine.When(scene, ("seen",))
        assert by_id[entry].text == "She called off the wedding to Tom Reeder."


def test_a_wedding_that_goes_ahead_never_writes_it_and_no_state_writes_both() -> None:
    cough, again = _states("bryony_tom_cough"), _states("bryony_tom_again")
    seen = {scene: 0 for scene in ENTRIES}
    for c, a in product(cough, again):
        written = _written(c, a)
        if written is None:
            continue
        assert len(written) <= 1, (c, a)
        called = c in CALLED["bryony_tom_cough"] or a in CALLED["bryony_tom_again"]
        assert bool(written) == called, (c, a)
        seen.update({s: seen[s] + 1 for s, e in ENTRIES.items() if e in written})
    assert all(seen.values()), seen
