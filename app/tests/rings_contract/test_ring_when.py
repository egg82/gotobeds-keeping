"""A `when` on where a ring stands (`engine/back_room/wall.py`, `ring_state`; `content/when_checks.py`, `ring_when`):
`{"ring": id, "is": [...]}` holds by whether the ring was never hung, is on the wall, or how its keeping ended; and the
load checks name an unknown ring, an unknown state and a visit waiting on it."""
from dataclasses import replace

from gotobeds_app.content.when_checks import ring_when
from gotobeds_app.engine import Hung, When, ring_state, scene_from_data
from gotobeds_app.engine.passing.beat_state import holds
from tests.ending_contract.shipped_walk import shipped_world, walk


def test_a_ring_is_unhung_on_the_wall_or_ended_as_recorded_and_the_wall_wins():
    state = replace(walk(), wall=(), released=())
    assert ring_state(state, "sedge_alms") == "unhung"
    assert ring_state(replace(state, released=(("sedge_alms", "lapsed"),)), "sedge_alms") == "lapsed"
    rehung = replace(state, released=(("sedge_alms", "released"),), wall=(Hung("sedge_alms", 400, ("wat",)),))
    assert ring_state(rehung, "sedge_alms") == "hung"


def test_a_when_on_a_ring_parses_and_holds_by_its_state():
    when = scene_from_data({"id": "s", "cast": [], "lines": [], "source": "draft",
                            "when": [{"beat": "b", "is": ["seen"]}, {"ring": "sedge_alms", "is": ["lapsed"]}]}).when
    assert when is not None and when.also == (When(None, ("lapsed",), ring="sedge_alms"),)
    w, state = shipped_world(), replace(walk(), released=(("sedge_alms", "lapsed"),))
    assert holds(state, w, When(None, ("lapsed",), ring="sedge_alms"))
    assert not holds(state, w, When(None, ("hung", "released"), ring="sedge_alms"))


def test_the_checks_name_an_unknown_ring_an_unknown_state_and_a_visit_waiting_on_a_ring():
    content = shipped_world().content
    def problems(when: When, is_visit: bool = False) -> list[tuple[str, str]]:
        return [(p.where, p.reason) for p in ring_when(content, "w", when, is_visit)]
    assert problems(When(None, ("unhung", "hung", "lapsed", "let_go", "released"), ring="sedge_alms")) == []
    assert problems(When(None, ("lapsed",), ring="nope")) == [("w.ring", "unknown_id")]
    assert problems(When(None, ("gone",), ring="sedge_alms")) == [("w.is[0]", "unknown_state")]
    assert problems(When(None, ("lapsed",), ring="sedge_alms"), True) == [("w.is[0]", "unsettled_state")]
