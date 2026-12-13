"""Cobb's taking keeps every patron a route (`sim/branches/takings/check.py`; docs/decisions/marsh.md, "The notice takes
what the weighing wrote"): the check's own routes name real content, and it goes red on a way whose only route needs the
item, on an item no weighing wrote, and on a control route the item does not close. The full check runs in the floor;
here only runs short enough for the per-test ceiling."""
import pytest

from gotobeds_app.engine import State, World
from gotobeds_app.services import shipped
from gotobeds_app.sim.branches.takings import check
from gotobeds_app.sim.branches.takings.check import Played, bad_own_aims, check_takings, own_routes, rare_items

MOSS_DAY = 164
"""The day after the steered run calls Hob's dog back, and after the day 53 weighing that writes the sundew down."""
MOSS = "Hob's dog called back from the fen, every patron served for the most trust"


def _details(taking: check.Taking) -> list[str]:
    return [f.violation.detail for f in taking.failures]


def test_the_checks_own_routes_name_real_content_and_their_controls_rare_items() -> None:
    world = shipped().world()
    routes, controls = own_routes(world)
    assert routes and all(not bad_own_aims(shipped(), r) for r in routes)
    assert set(controls) <= {r.name for r in routes} and set(controls.values()) <= set(rare_items(world))
    assert controls[MOSS] == "sundew"


def test_a_way_whose_only_route_needs_the_item_fails_and_the_route_shows_closed(monkeypatch: pytest.MonkeyPatch) -> None:
    """Hob's dog called back stands for a patron's way: the only route reaching it needs sundew for the calling."""
    world = shipped().world()
    routes, _ = own_routes(world)
    moss = next(r for r in routes if r.name == MOSS)
    def hob(w: World) -> tuple[str, ...]:
        return ("way:hob",)

    def moss_called(w: World, state: State, t: str) -> bool:
        return ("hob_moss", "moss_called") in state.results
    monkeypatch.setattr(check, "targets", hob)
    monkeypatch.setattr(check, "reached", moss_called)
    (taking,) = check_takings(shipped(), ("sundew",), ((moss,), {MOSS: "sundew"}), day=MOSS_DAY, jobs=2)
    assert _details(taking) == ["way:hob reached by no route with sundew never held, so Cobb's notice could take its last route"]
    assert [(c.route, c.targets, c.aims) for c in taking.closed] == [(MOSS, ("way:hob",), ("hob_moss:moss_called",))]
    assert taking.written_by == (MOSS,)


def test_an_ending_whose_only_route_needs_the_item_fails_and_one_kept_by_another_route_passes() -> None:
    world = shipped().world()
    first, second = own_routes(world)[0][:2]
    both = Played(frozenset({"spread_thin", "nine_nights"}), frozenset(), frozenset({"sundew"}))
    other = Played(frozenset({"nine_nights"}), frozenset(), frozenset())
    taking = check.judged("sundew", (first, second), [both, other], [other, other], {})
    assert taking.kept == (("nine_nights", 2), ("spread_thin", 0))
    assert _details(taking) == ["spread_thin reached by no route with sundew never held, so Cobb's notice could take its last route"]


def test_an_item_no_weighing_wrote_and_a_control_it_leaves_open_both_fail() -> None:
    world = shipped().world()
    route = own_routes(world)[0][0]
    seen = Played(frozenset({"way:wat"}), frozenset(), frozenset({"sundew"}))
    taking = check.judged("camphor", (route,), [seen], [seen], {route.name: "camphor"})
    assert taking.closed == () and taking.kept == (("way:wat", 1),)
    assert _details(taking) == ["no route's weighing writes camphor down, so the check never sees what taking it closes",
                                f"control route {route.name} is not closed with camphor struck, so the check cannot see a closing"]
