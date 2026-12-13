"""A scene's `lets_go` (`engine/content/__init__.py`, the scene format; `counter/visits.py`): as the scene is seen, every
holder of that ring in its cast lets go, and when none is left the ring comes off the wall, recorded `"let_go"`. The
reference check names a ring that does not exist, or one nobody in the cast holds."""
from dataclasses import replace
from typing import Any

from gotobeds_app.engine import Hung, Next, World, content_from_data
from tests.back_room_contract.build import Case, Keeping, content_data
from tests.content_contract.build import data as checked_data, listing
from tests.visits_contract.build import calendar, do, place


def _world(cast: list[str]) -> World:
    d = content_data()
    d["scenes"] = [{"id": "s_go", "cast": cast, "lines": ["l"], "lets_go": "r", "source": "draft"}]
    d["days"]["played"][0]["afternoon"] = ["s_go"]
    return World(calendar(), content_from_data(d), {"case": Case()}, {"k": Keeping()})


def _seen(cast: list[str], holders: tuple[str, ...]) -> Any:
    w = _world(cast)
    state = replace(place(w, 1, "afternoon"), wall=(Hung("r", 4, holders),))
    return do(state, w, Next())


def test_the_last_holder_letting_go_takes_the_ring_off_the_wall() -> None:
    after = _seen(["pat"], ("pat",))
    assert after.wall == () and after.released == (("r", "let_go"),) and dict(after.results)["s_go"] == "seen"


def test_one_holder_of_two_letting_go_leaves_the_ring_hanging() -> None:
    after = _seen(["pat"], ("pat", "reg"))
    assert after.wall == (Hung("r", 4, ("reg",)),) and after.released == ()


def test_a_cast_that_holds_nothing_changes_nothing() -> None:
    after = _seen(["reg"], ("pat",))
    assert after.wall == (Hung("r", 4, ("pat",)),) and after.released == ()


def _lets_go(ring: str) -> list[tuple[str, str]]:
    d = checked_data()
    d["rings"] = [{"id": "rg", "name": "Ring", "subject": "Ring", "strip": "Ring", "villager": "ann", "kept": None, "threading": "ring_a", "due": "09-29",
                   "holders": ["ann"], "source": "draft"}]
    d["scenes"][0]["lets_go"] = ring
    return [(w, r) for w, r, _ in listing(d) if w.startswith("scenes[0]")]


def test_the_check_names_an_unknown_ring_and_a_cast_holding_none() -> None:
    assert _lets_go("rg") == []
    assert _lets_go("nope") == [("scenes[0].lets_go", "unknown_id")]
    d = checked_data()
    d["rings"] = [{"id": "rg", "name": "Ring", "subject": "Ring", "strip": "Ring", "villager": "ann", "kept": None, "threading": "ring_a", "due": "09-29",
                   "holders": ["ann"], "source": "draft"}]
    d["scenes"][0]["cast"] = ["bo"]
    d["scenes"][0]["lets_go"] = "rg"
    assert [(w, r) for w, r, _ in listing(d) if w.startswith("scenes[0]")] == [("scenes[0].lets_go", "not_a_holder")]
