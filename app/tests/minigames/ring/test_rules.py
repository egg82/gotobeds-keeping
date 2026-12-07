"""The ring rules, directed: what each kind does to its neighbours, the steps a plan allows, and tying off."""
from dataclasses import replace

import pytest

from gotobeds_app.minigames.ring import Act, Outcome, Plan, Refused, case_from_data, commit, lift, place, reading, start
from tests.minigames.ring.sample import base, base_data, charm, small


def ring(*ids: str | None) -> Plan:
    return Plan(tuple(ids))


def verdict(*ids: str | None) -> str:
    return reading(base(), ring(*ids)).verdict


def test_a_hold_beside_a_namer_holds_the_named_subject_fast() -> None:
    r = reading(base(), ring("tooth", "ring", None, None, None, None))
    assert r.verdict == "fast" and r.acts == (Act(1, 0, "kit", "hold"),)
    assert r.subjects["kit"].state == "held" and not r.subjects["kit"].asked


def test_a_hold_only_through_a_namer_that_asks_is_asked() -> None:
    assert verdict("hand", "ring", None, None, None, None) == "asked"


def test_one_hold_through_a_namer_that_does_not_ask_makes_it_fast() -> None:
    assert verdict("hand", "ring", "tooth", None, None, None) == "fast"


def test_a_free_beats_a_hold_and_a_root_stops_the_free() -> None:
    assert verdict("feather", "tooth", "ring", None, None, None) == "freed"
    assert verdict("feather", "tooth", "ring", "grass", None, None) == "freed"
    assert verdict("grass", "feather", "tooth", "ring", None, None) == "freed"
    assert verdict("feather", "tooth", "grass", None, None, None) == "unheld"
    r = reading(base(), ring("feather", "tooth", "ring", None, "grass", "hand"))
    assert r.verdict == "fast" and r.subjects["kit"].rooted


def test_a_lead_quiets_every_non_lead_neighbour_and_nothing_further() -> None:
    r = reading(base(), ring("ring", "tooth", "lead", "hand", None, None))
    assert r.quiet == (1, 3) and r.verdict == "unheld"
    assert verdict("lead", "feather", "tooth", "ring", None, None) == "fast"
    assert verdict("lead", "tooth", "ring", None, None, None) == "unheld"


def test_an_empty_place_keeps_its_neighbours_apart_and_the_cord_closes_round() -> None:
    assert verdict("tooth", None, "ring", None, None, None) == "unheld"
    assert verdict("tooth", None, None, None, None, "ring") == "fast"


def test_an_open_thread_does_not_close_so_an_end_has_one_neighbour() -> None:
    closed = reading(base(), ring("tooth", "ring", None, None, None, "feather"))
    assert closed.verdict == "freed", "closed, the last place is beside the first"
    opened = reading(replace(base(), open=True), ring("tooth", "ring", None, None, None, "feather"))
    assert opened.verdict == "fast" and opened.acts == (Act(1, 0, "kit", "hold"),)
    assert reading(replace(base(), open=True), ring("tooth", "feather", "ring", None, None, None)).verdict == "freed"


def test_with_nothing_threaded_the_goal_is_unheld() -> None:
    r = reading(base(), start(base()))
    assert r == reading(base(), ring(None, None, None, None, None, None))
    assert r.verdict == "unheld" and r.quiet == () and r.acts == ()


@pytest.mark.parametrize(("charm", "at", "reason"), [
    ("nope", 0, "unknown_charm"), ("ring", 6, "bad_place"), ("ring", -1, "bad_place"),
    ("ring", 0, "place_taken"), ("tooth", 2, "charm_used"),
])
def test_place_refuses_and_changes_nothing(charm: str, at: int, reason: str) -> None:
    plan = ring("tooth", None, None, None, None, None)
    with pytest.raises(Refused) as e:
        place(base(), plan, charm, at)
    assert e.value.reason == reason and plan.ring[0] == "tooth"


def test_place_and_lift_are_free_and_return_new_plans() -> None:
    p0 = start(base())
    p1 = place(base(), p0, "ring", 4)
    assert p0.ring == (None,) * 6 and p1.ring == (None, None, None, None, "ring", None)
    assert lift(base(), p1, 4) == p0
    for at, reason in ((4, "place_empty"), (9, "bad_place")):
        with pytest.raises(Refused) as e:
            lift(base(), p0, at)
        assert e.value.reason == reason


def test_commit_refuses_a_ring_with_an_empty_place() -> None:
    with pytest.raises(Refused) as e:
        commit(small(), ring("tooth", "bit", None))
    assert e.value.reason == "incomplete_plan"


def test_a_ring_that_holds_gives_its_authored_outcome() -> None:
    assert commit(base(), ring("feather", "grass", "hand", "ring", "tooth", "lead")) == Outcome("held", "asked", "kept_asked")
    assert commit(small(), ring("tooth", "bit", "grass")) == Outcome("held", "fast", "kept")


def test_a_ring_that_does_not_hold_is_slack_and_costs_nothing() -> None:
    assert commit(small(), ring("tooth", "bit", "feather")) == Outcome("slack", "freed", None)
    assert commit(small(), ring("bit", "grass", "feather")) == Outcome("slack", "unheld", None)


def test_a_verdict_the_case_does_not_list_is_slack_even_when_held() -> None:
    only_asked = replace(base(), holds={"asked": "kept_asked"})
    assert commit(only_asked, ring("feather", "grass", "ring", "tooth", "hand", "lead")).kind == "slack"


def test_a_lead_is_never_quiet_even_beside_another_lead() -> None:
    data = base_data()
    data["charms"][4] = charm("lead2", "lead")
    r = reading(case_from_data(data), ring("lead", "lead2", "tooth", "ring", None, None))
    assert r.quiet == (2,) and r.verdict == "unheld"
