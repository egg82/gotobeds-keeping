"""Until the scene that introduces the Assessor has been seen, every day the page shows names his event "The inspector"
(`assessor.json`, `unmet`), never Cobb: the state's strip and chalk, the saves list's summary, the waitable list, the wait
and End previews and the wall calendar. Once it has been seen they say Cobb. Along a sim run, at every state."""
import json
from functools import cache

from gotobeds_app import engine
from gotobeds_app.api.play_views import state_view
from gotobeds_app.api.save_views import summary_of
from gotobeds_app.api.schedule_views import schedule_view
from gotobeds_app.api.time_views import waitables_view
from gotobeds_app.api.views.end_slot import end_slot_view
from gotobeds_app.api.play_views import preview_view
from gotobeds_app.sim import play
from gotobeds_app.sim.run import new_game
from tests.sim_contract.lib import library

WORLD = library().world()
INTRO = ("cobb_introduced", "seen")


@cache
def states() -> tuple[engine.State, ...]:
    state = new_game(4, WORLD)
    out: list[engine.State] = []
    for command in play(library(), 4, "diligent", 6, checked=False).log:
        out.append(state)
        state = engine.apply(state, command, WORLD)
    return tuple(out)


def shown(state: engine.State) -> dict[str, str]:
    """Every payload a page shows days in, by name, as JSON text."""
    views = {"state": state_view(1, state, WORLD).model_dump_json(),
             "summary": summary_of(state, WORLD).model_dump_json(),
             "waitable": waitables_view(state, WORLD).model_dump_json(),
             "end_slot": end_slot_view(state, WORLD).model_dump_json(),
             "schedule": schedule_view(state, WORLD).model_dump_json()}
    views.update({f"wait_{w.id}": preview_view(engine.preview_wait(state, WORLD, w.id), state, WORLD).model_dump_json()
                  for w in engine.waitable(state, WORLD) if w.preview is not None})
    return views


def test_before_the_introduction_no_payload_says_cobb_and_the_event_is_the_inspector() -> None:
    checked = named = 0
    for state in states():
        met = INTRO in state.results
        views = shown(state)
        counter = json.loads(views["state"])["counter"]
        at_the_scene = counter is not None and counter["beat"] == "cobb_introduced"
        if at_the_scene:
            continue  # his own scene is on the page: the introduction itself
        for name, text in views.items():
            checked += 1
            if not met:
                assert "Cobb" not in text, (state.day, state.slot, name)
            named += '"name":"The inspector"' in text or '"Inspector"' in text
    assert checked > 100 and named > 50, (checked, named)


def test_after_the_introduction_the_strip_says_cobb() -> None:
    after = [s for s in states() if INTRO in s.results]
    assert after, "the run reaches his introduction"
    for state in after[:5]:
        text = shown(state)["state"]
        assert '"village_names":["Mr Cobb"]' in text or '"events":[{"id":"cobb","name":"Mr Cobb"' in text
        assert "The inspector" not in text
    assert any('"name":"Mr Cobb"' in shown(s)["waitable"] for s in after[:5])


def test_the_unmet_names_come_from_the_content_and_name_a_scene() -> None:
    law = WORLD.content.assessor
    assert law is not None and law.unmet is not None
    assert (law.unmet.until, law.unmet.name, law.unmet.village_name) == ("cobb_introduced", "The inspector", "Inspector")
    assert any(s.id == law.unmet.until for s in WORLD.content.scenes)
    assert "Cobb" not in json.dumps([law.unmet.name, law.unmet.village_name])
