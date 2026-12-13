"""The shipped content shows every visitor go, every way their visit can end (docs/decisions/counter.md, "Every visit
ends with the visitor going"): each reachable ending resolves to an exit line with the door's cue, and a shared exit
fills in who is going and when their work is promised."""
from gotobeds_app import engine
from gotobeds_app.api.views.exits import exit_line
from gotobeds_app.content.exits.checks import reachable, stocked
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
        for kind in sorted(reachable(v, stocked(LIB.content))):
            line = v.leaves.get(kind) if kind == "traded" else exit_line(WORLD, v, kind)
            if line is None and not (kind == "traded" and v.id in follows):
                missing.append((v.id, kind))
            elif line is not None:
                assert any(s.cue in ("door", "back_door") for s in lines[line].spans), line
    assert LIB.content.visits and missing == []
