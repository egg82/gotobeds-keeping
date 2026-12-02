"""A `when` on how far a patron's way has come (`engine/standing/pages.py`, `way_state`; `content/when_checks.py`,
`way_when`): `{"way": patron, "is": [...]}` holds by whether none of that patron's pieces is written, some are, or the
finishing piece is; it can only grow, so a "no" from `possible` is certain; and the load checks name a patron with no
way's page, an unknown state and a visit waiting on it."""
from dataclasses import replace

from gotobeds_app.content.when_checks import way_when
from gotobeds_app.engine import When, scene_from_data, way_state
from gotobeds_app.engine.passing.beat_state import holds
from gotobeds_app.engine.passing.reach import possible
from tests.ending_contract.shipped_walk import shipped_world, walk


def test_a_way_is_unstarted_then_started_by_any_piece_then_finished_by_its_finishing_piece():
    w, state = shipped_world(), walk()
    assert way_state(state, w, "wat") == "unstarted"
    started = replace(state, learned=(*state.learned, ("wat_way_order", 10)))
    assert way_state(started, w, "wat") == "started"
    assert way_state(replace(started, learned=(*started.learned, ("wat_way_taught", 150))), w, "wat") == "finished"
    assert way_state(replace(state, learned=(("wat_way_taught", 150),)), w, "wat") == "finished"


def test_a_when_on_a_way_parses_and_holds_by_its_state():
    when = scene_from_data({"id": "s", "cast": [], "lines": [], "source": "draft",
                            "when": [{"beat": "b", "is": ["seen"]}, {"way": "bryony", "is": ["started"]}]}).when
    assert when is not None and when.also == (When(None, ("started",), way="bryony"),)
    w, state = shipped_world(), walk()
    assert holds(state, w, When(None, ("started",), way="bryony"))
    assert not holds(state, w, When(None, ("started", "finished"), way="lettice"))


def test_a_written_piece_is_never_unwritten_so_unstarted_cannot_come_back():
    w, state = shipped_world(), replace(walk(), ending=None)
    assert not possible(state, w, When(None, ("unstarted",), way="bryony"))
    assert possible(state, w, When(None, ("unstarted",), way="lettice"))
    assert possible(state, w, When(None, ("started",), way="lettice"))
    assert not possible(walk(), w, When(None, ("started",), way="lettice")), "once an ending is fixed, nothing is written"


def test_the_checks_name_an_unknown_patron_an_unknown_state_and_a_visit_waiting_on_a_way():
    content = shipped_world().content
    def problems(when: When, is_visit: bool = False) -> list[tuple[str, str]]:
        return [(p.where, p.reason) for p in way_when(content, "w", when, is_visit)]
    assert problems(When(None, ("started", "finished", "unstarted"), way="wat")) == []
    assert problems(When(None, ("started",), way="hob")) == [("w.way", "unknown_id")]
    assert problems(When(None, ("begun",), way="wat")) == [("w.is[0]", "unknown_state")]
    assert problems(When(None, ("started",), way="wat"), True) == [("w.is[0]", "unsettled_state")]
