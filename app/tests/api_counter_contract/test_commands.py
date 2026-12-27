"""`next`, `serve` and `trade` as posted commands: what changes, what is said, and what a refusal leaves."""
from collections.abc import Mapping

import pytest

from .play import CASE, SERVE, Maker, Play, another_save, start


def refused(play: Play, kind: str, payload: Mapping[str, object], reason: str) -> None:
    """A refusal is 422 with its reason code and changes nothing a later read can see."""
    before_state, before_log = play.state().json(), play.log
    result = play.send(kind, payload)
    assert (result.status_code, result.json()) == (422, {"error": reason})
    assert play.log == before_log and play.state().json() == before_state


@pytest.mark.parametrize(("kind", "payload", "reason"), [
    ("serve", {"visit": CASE, "condition": "gran_tired", "remedy": "cordial"}, "fizzled"),
    ("serve", {"visit": CASE, "condition": "nobody", "remedy": "tonic"}, "unknown_condition"),
    ("serve", {"visit": CASE, "condition": "gran_tired", "remedy": "nothing"}, "unknown_remedy"),
    ("serve", {"visit": "wilf_eels", **{"condition": "gran_tired", "remedy": "tonic"}}, "not_here"),
    ("serve", {"visit": "nobody_at_all", "condition": "gran_tired", "remedy": "tonic"}, "not_here"),
    ("trade", {"visit": CASE}, "not_here"),
    ("trade", {"visit": "wilf_eels"}, "not_here"),
    ("serve", {"visit": CASE}, "bad_payload"),
    ("trade", {"visit": 3}, "bad_payload"),
    ("next", {"extra": 1}, "bad_payload"),
])
def test_a_refused_command_answers_422_with_its_reason_and_writes_nothing(make_client: Maker, kind: str,
                                                                          payload: Mapping[str, object], reason: str):
    refused(start(make_client), kind, payload, reason)


def test_a_refused_serve_may_be_tried_again_with_the_same_log(make_client: Maker):
    play = start(make_client)
    refused(play, "serve", {"visit": CASE, "condition": "gran_tired", "remedy": "cordial"}, "fizzled")
    assert play.send("serve", SERVE).status_code == 200


@pytest.mark.parametrize(("kind", "payload"), [("next", {}), ("serve", SERVE), ("end_slot", {})])
def test_a_stale_after_is_409_and_writes_nothing(make_client: Maker, kind: str, payload: Mapping[str, object]):
    play = start(make_client)
    before = play.state().json()
    for after in (1, 5):
        result = play.send(kind, payload, after=after)
        assert (result.status_code, result.json()) == (409, {"error": "stale"})
    assert play.state().json() == before
    play.past_first()
    late = play.send(kind, payload, after=0)
    assert (late.status_code, late.json()) == (409, {"error": "stale"})
    assert play.state().json()["commands"] == 1


def test_a_retried_serve_that_already_landed_is_stale_not_applied_twice(make_client: Maker):
    play = start(make_client)
    assert play.send("serve", SERVE, after=0).status_code == 200
    again = play.send("serve", SERVE, after=0)
    assert (again.status_code, again.json()) == (409, {"error": "stale"})
    assert play.state().json()["commands"] == 1


def test_saves_do_not_share_a_counter(make_client: Maker):
    play = start(make_client)
    other = another_save(play)
    play.past_first()
    assert other.state().json()["counter"]["beat"] == CASE
    assert play.state().json()["counter"]["beat"] == "sleep_tea_label"


def test_the_counter_in_a_command_result_is_the_one_the_state_route_gives(make_client: Maker):
    play = start(make_client)
    play.past_first()
    for kind, payload in [("next", {}), ("end_slot", {}), ("trade", {"visit": "wilf_eels"})]:
        assert play.send(kind, payload).json()["state"] == play.state().json()
