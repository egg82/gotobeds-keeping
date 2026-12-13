"""The shipped content shows every visitor go, every way their visit can end (docs/decisions/counter.md, "Every visit
ends with the visitor going"): each reachable ending resolves to an exit line with the door's cue, and a shared exit
fills in who is going and when their work is promised."""
from dataclasses import replace

from gotobeds_app import engine
from gotobeds_app.api.views.exits import exit_line
from gotobeds_app.content.exits.checks import check_exits, reachable
from gotobeds_app.content.exits.held import sure
from gotobeds_app.services import shipped

LIB = shipped()
WORLD = LIB.world()


def test_the_shipped_content_names_a_shared_exit_for_every_ending_but_a_trade():
    assert LIB.content.exits is not None
    assert set(LIB.content.exits) == set(engine.content.model.LEAVE_KINDS) - set(engine.content.model.OWN_ONLY_KINDS)


def test_every_way_every_visit_can_end_has_an_exit_with_the_door():
    lines = {x.id: x for x in LIB.content.lines}
    follows = {s.when.beat for s in LIB.content.scenes if s.leaves is not None and s.when is not None}
    missing: list[tuple[str, str]] = []
    for v in LIB.content.visits:
        for kind in sorted(reachable(v, WORLD)):
            line = v.leaves.get(kind) if kind == "traded" else exit_line(WORLD, v, kind)
            if line is None and not (kind == "traded" and v.id in follows):
                missing.append((v.id, kind))
            elif line is not None:
                assert any(s.cue in ("door", "back_door") for s in lines[line].spans), line
    assert LIB.content.visits and missing == []


def test_josiahs_bottles_are_sure_at_his_cart_and_amoss_sleep_tea_is_not_so_his_honey_visits_need_a_left_exit():
    visits = {v.id: v for v in LIB.content.visits}
    assert sure(WORLD, visits["josiah_cart"]) == "bottled_stock" and "left" not in visits["josiah_cart"].leaves
    amos = ("amos_honey_winter", "amos_honey_first", "amos_honey_second")
    assert all(sure(WORLD, visits[x]) is None and "left" in reachable(visits[x], WORLD) for x in amos)
    planted = replace(LIB.content, visits=tuple(
        replace(v, leaves={k: x for k, x in v.leaves.items() if k != "left"}) if v.id in amos else v for v in LIB.content.visits))
    assert [p.reason for p in check_exits(planted, LIB.calendar) if p.where.endswith(".leaves.left")] == ["missing_own_exit"] * 3
