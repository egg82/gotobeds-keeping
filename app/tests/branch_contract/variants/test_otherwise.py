"""The branch check steers one "otherwise" run for a base with variants, every condition of what it reads in its
first state, and a run per condition and state for any other gated beat (`sim/branches/steering/otherwise.py`); a base placed
on a played day is gated whether or not it has a `when` of its own (`check.gated`). A base narrowed to Ebba short of the back
step has the visits whose work brings her nearer let go, so its step variant does not play in its place."""
from typing import Any

import pytest

from gotobeds_app.content.variants.reads import with_reads
from gotobeds_app.engine import World, read_of
from gotobeds_app.sim.branches.check import gated
from gotobeds_app.sim.branches.placed import placed_days
from gotobeds_app.sim.branches.steering.otherwise import runs, short_of_step
from tests.content_contract.build import calendar, content, data
from tests.sim_contract.lib import library

CAST = {"cast": [], "lines": ["shop_says"], "source": "draft"}


def _world(**base: Any) -> World:
    d = data()
    d["scenes"] += [{"id": "tea", **CAST, "when": {"beat": "ann_visit", "is": ["o_tea", "o_tonic"]}},
                    {"id": "base", **CAST, "variants": ["tea"], **base}]
    d["days"]["played"][0]["night"] = ["tea", "base"]
    return World(calendar(), with_reads(content(d), {}, {}, {}))


def _runs(world: World, beat: str, states: frozenset[str] | None = None) -> list[tuple[int, str]]:
    when = next(w for b, _, w in gated(world) if b == beat)
    return runs(world, beat, when.conditions, states)


def test_a_base_with_no_when_of_its_own_is_gated_and_gets_one_otherwise_run() -> None:
    world = _world()
    assert [b for b, _, _ in gated(world)] == ["tea", "base"]
    assert _runs(world, "base") == [(0, "declined")]
    assert _runs(world, "tea") == [(0, "o_tea"), (0, "o_tonic")]


def test_the_otherwise_run_is_judged_on_the_keyed_condition_and_kept_to_the_states_asked_for() -> None:
    world = _world(when={"slept": "today", "is": ["awake"]})
    assert _runs(world, "base") == [(1, "declined")]
    assert _runs(world, "base", frozenset({"o_tea"})) == []


@pytest.mark.parametrize("base", ["echo_abner_carried", "echo_abner_offer_left"])
def test_a_base_short_of_the_back_step_lets_go_the_work_that_brings_ebba_nearer(base: str) -> None:
    world = library().world()
    when, day = read_of(world, base), placed_days(world)[base]
    assert when is not None
    aims = dict(short_of_step(world, when.conditions, day))
    assert (aims["wat_kit_renewal"], aims["bryony_keep_gran"], aims["lettice_forget"]) == ("none", "left", "left")
    assert not {"abner_offer", "abner_maud_yesterday"} & set(aims), "his carrying and a releasing bring her no nearer"
    assert all(placed_days(world)[b] <= day for b in aims)


def test_control_a_step_variant_and_a_scene_that_reads_no_post_let_nothing_go() -> None:
    world = library().world()
    for scene in ("echo_abner_carried_step", "hob_sweet_churn"):
        when = read_of(world, scene)
        assert when is not None
        assert short_of_step(world, when.conditions, placed_days(world)[scene]) == ()
