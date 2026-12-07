"""A ring released is the ring that was tied (`content/rings/tied_released.py`), over the shipped library: Gran's keeping,
threaded and later undone, passes as shipped; a cord with two charms swapped is reported; a ring the wall only renews
is not compared; a ring whose threading has a side effect may not be released at all."""
from dataclasses import replace

from gotobeds_app.content import Problem
from gotobeds_app.content.rings.tied_released import check_tied_released
from gotobeds_app.services import shipped


def _gran() -> list[Problem]:
    lib = shipped()
    return [p for p in check_tied_released(lib.content, lib.threadings, lib.unthreadings) if p.where == "unthreadings.gran_undone"]


def test_grans_undoing_releases_the_ring_her_keeping_tied() -> None:
    assert _gran() == []


def test_a_cord_with_two_charms_swapped_is_not_the_ring_that_was_tied() -> None:
    lib = shipped()
    undone = lib.unthreadings["gran_undone"]
    button, nail, feather, grass = undone.case.charms
    planted = {**lib.unthreadings, "gran_undone": replace(undone, case=replace(undone.case, charms=(button, feather, nail, grass)))}
    found = [p for p in check_tied_released(lib.content, lib.threadings, planted) if p.where == "unthreadings.gran_undone"]
    assert found == [Problem("unthreadings.gran_undone", "released_not_tied",
                             ("button feather nail grass", "button grass feather nail"))]


def test_a_releasing_on_a_ring_whose_threading_has_a_side_effect_is_reported() -> None:
    lib = shipped()
    gran = lib.threadings["gran_keeping"]
    assert check_tied_released(lib.content, {**lib.threadings, "gran_keeping": replace(gran, side=lib.threadings["cottage_keeping"].side)},
                               lib.unthreadings) == (Problem("unthreadings.gran_undone", "side_released"),)


def test_no_play_reaches_a_releasing_on_a_side_effect_ring() -> None:
    """`side_released` is a load-time guard, never a refusal a player meets: a releasing is offered only for a reply that
    names its case (`back_room/release.py`), and the shipped content has none on a ring tied with a side effect."""
    lib = shipped()
    side = {r.id for r in lib.content.rings if r.threading is not None and lib.threadings[r.threading].side is not None}
    assert side == {"cottage"}, "control: the cottage's keeping has a side effect"
    assert not [c for c, u in lib.unthreadings.items() if u.ring in side]
    assert not [k for v in lib.content.visits for k, r in v.on_outcome.items()
                if r.releases is not None and lib.unthreadings[r.releases].ring in side]


def test_a_ring_only_renewed_from_the_wall_is_not_compared() -> None:
    lib = shipped()
    found = check_tied_released(lib.content, lib.threadings, lib.unthreadings)
    assert not any(p.where.startswith("unthreadings.sedge_") for p in found)
    assert all(r.threading is None for r in lib.content.rings if r.id.startswith("sedge_"))
