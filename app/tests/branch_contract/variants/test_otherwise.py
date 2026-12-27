"""The branch check steers one "otherwise" run for a base with variants, every condition of what it reads in its
first state, and a run per condition and state for any other gated beat (`sim/branches/steering/otherwise.py`); a base placed
on a played day is gated whether or not it has a `when` of its own (`check.gated`). A base narrowed to Ebba short of the back
step has the visits whose work brings her nearer let go, so its step variant does not play in its place."""
from typing import Any


from gotobeds_app.content.variants.reads import with_reads
from gotobeds_app.engine import World
from gotobeds_app.sim.branches.check import gated
from gotobeds_app.sim.branches.steering.otherwise import runs
from tests.content_contract.build import calendar, content, data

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
