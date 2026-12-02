"""The simulator's threading check: quiet on the shipped cases, red on a case with no winning ring and on a guided
First that does not end held, and it checks every shipped case (not none)."""

from dataclasses import replace

from gotobeds_app.content import Library
from gotobeds_app.minigames.ring import Commit, Guide, Place, Step
from gotobeds_app.sim import check_cases
from tests.sim_contract.lib import library


def _with(lib: Library, **cases: object) -> Library:
    return replace(lib, threadings={**lib.threadings, **cases})


def test_the_shipped_threadings_are_checked_and_solve() -> None:
    lib = library()
    assert "kit_keeping" in lib.threadings
    assert check_cases(lib) == []


def test_a_threading_with_no_winning_ring_goes_red() -> None:
    lib = library()
    kit = lib.threadings["kit_keeping"]
    broken = replace(kit, holds={"asked": "x"}, guide=None)
    found = check_cases(_with(lib, kit_keeping=broken))
    assert [v.detail for v in found] == ["kit_keeping fails no_winner,unreachable_hold"]


def test_a_guided_first_that_does_not_end_held_goes_red() -> None:
    lib = library()
    kit = lib.threadings["kit_keeping"]
    assert kit.guide is not None
    swap = {"grass": "feather", "feather": "grass"}  # the feather lands beside the tooth and frees Kit
    steps = [replace(s, act=Place(swap[s.act.charm], s.act.at)) if isinstance(s.act, Place) and s.act.charm in swap else s
             for s in kit.guide.steps]
    found = check_cases(_with(lib, kit_keeping=replace(kit, guide=Guide(tuple(steps), kit.guide.done))))
    assert [v.detail for v in found] == ["kit_keeping fails guide_slack", "kit_keeping: the guided ring does not hold"]


def test_a_guide_whose_step_the_rules_refuse_goes_red_without_crashing() -> None:
    lib = library()
    kit = lib.threadings["kit_keeping"]
    guide = Guide((Step(Place("tooth", 0), (), "d", "w"), Step(Place("bit", 0), (), "d", "w"), Step(Commit(), (), "d", "w")), "w")
    found = check_cases(_with(lib, kit_keeping=replace(kit, guide=guide)))
    assert [v.detail for v in found] == ["kit_keeping fails guide_refused", "kit_keeping: the guide's step is refused as place_taken"]
