"""The solver: rings are counted once per turning and flipping, and each check fails on a planted bad case (and only
that one)."""
from dataclasses import replace
from itertools import permutations
from typing import Any

from gotobeds_app.minigames.ring import MAX_WIN_SHARE, Plan, canonical, case_from_data, check_case, reading, rings, winners
from tests.minigames.ring.sample import base, base_data, charm, small, small_data


def test_canonical_is_the_same_for_every_turning_and_flipping() -> None:
    r = ("a", "b", "c", "d")
    forms = {canonical(r[k:] + r[:k]) for k in range(4)} | {canonical((r[::-1])[k:] + (r[::-1])[:k]) for k in range(4)}
    assert forms == {("a", "b", "c", "d")}
    assert canonical(("a", "c", "b", "d")) != canonical(r)


def test_an_open_thread_is_the_same_only_when_reversed() -> None:
    r = ("a", "b", "c", "d")
    assert canonical(r[::-1], closed=False) == canonical(r, closed=False) == ("a", "b", "c", "d")
    assert canonical(("b", "c", "d", "a"), closed=False) != canonical(r, closed=False), "turning it is a different thread"
    assert (len(rings(small())), len(rings(replace(small(), open=True)))) == (4, 12)


def test_the_reading_depends_only_on_who_sits_beside_whom() -> None:
    case = base()
    for ring in permutations([c.id for c in case.charms]):
        assert reading(case, Plan(ring)).verdict == reading(case, Plan(canonical(ring))).verdict


def test_the_mock_up_six_place_keeping_counts_as_the_mock_up_solver_counted_it() -> None:
    # The mock-up's solve.js printed: 60 distinct rings, {"asked":8,"freed":18,"unheld":24,"fast":10}.
    every = rings(base())
    assert len(every) == 60
    assert {v: sum(r.verdict == v for r in every) for v in ("fast", "asked", "unheld", "freed")} == {
        "fast": 10, "asked": 8, "unheld": 24, "freed": 18}
    assert len(winners(base())) == 18


def test_a_case_offering_more_charms_than_places_counts_every_choice() -> None:
    assert [(r.charms, r.verdict) for r in rings(small())] == [
        (("bit", "feather", "grass"), "unheld"), (("bit", "feather", "tooth"), "freed"),
        (("bit", "grass", "tooth"), "fast"), (("feather", "grass", "tooth"), "unheld"),
    ]


def test_both_samples_pass_every_check() -> None:
    for case in (base(), small()):
        v = check_case(case)
        assert v.ok and v.failures == () and v.win_share <= MAX_WIN_SHARE


def variant(**edits: Any) -> list[str]:
    data = small_data()
    data.update(edits)
    return list(check_case(case_from_data(data)).failures)


def test_no_ring_holding_fails_no_winner_and_the_hold_is_unreachable() -> None:
    data = small_data()
    del data["guide"]
    data["charms"] = [charm("tooth", "name", names="kit"), charm("grass", "root"), charm("feather", "free")]
    assert list(check_case(case_from_data(data)).failures) == ["no_winner", "unreachable_hold"]


def test_too_many_winning_rings_fails_shortcut_guess() -> None:
    data = small_data()
    data["charms"][3] = charm("grass2", "root")
    assert list(check_case(case_from_data(data)).failures) == ["shortcut_guess"]


def test_a_hold_no_ring_reaches_fails_unreachable_hold() -> None:
    assert variant(holds={"fast": "kept", "asked": "kept_asked"}) == ["unreachable_hold"]


def test_two_holds_sharing_an_outcome_fail_same_outcome() -> None:
    data = base_data()
    data["holds"] = {"fast": "same", "asked": "same"}
    assert list(check_case(case_from_data(data)).failures) == ["same_outcome"]


def test_a_broken_guide_fails_the_case_with_its_code() -> None:
    data = small_data()
    data["guide"]["steps"][2]["act"]["charm"] = "feather"
    assert list(check_case(case_from_data(data)).failures) == ["guide_slack"]
