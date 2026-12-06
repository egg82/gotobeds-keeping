"""Seeing a shelf's clue (`engine/counter/clue.py`, docs/decisions/counter.md, "A shelf is put in order in page state;
its clue is the server's"): the page's `find_clue` records it once, spends nothing, writes the grimoire entry keyed on
it, and shows on the shelf view as found."""
from dataclasses import replace

import pytest

from gotobeds_app.api.views.front import shelves_view
from gotobeds_app.api.views.grimoire import grimoire_view
from gotobeds_app.services import Services
from gotobeds_app.content import load_content
from gotobeds_app.content import check_grimoire
from gotobeds_app.engine import Entry, FindClue, Found, Refused, apply, from_wire, new_game, to_wire
from gotobeds_app.engine.content.model_grimoire import Grimoire

LIBRARY = load_content()
WORLD = LIBRARY.world()
NAMED = Services().named
ENTRY = "ebba_mark_stuck"


def test_the_command_is_stored_as_a_kind_and_a_shelf_and_refuses_what_it_cannot_honour() -> None:
    assert to_wire(FindClue("ebba")) == ("find_clue", {"shelf": "ebba"})
    assert from_wire("find_clue", {"shelf": "ebba"}) == FindClue("ebba")
    wrong: tuple[dict[str, object], ...] = ({}, {"shelf": 3}, {"shelf": "ebba", "x": 1})
    for payload in wrong:
        with pytest.raises(Refused, match="bad_payload"):
            from_wire("find_clue", payload)
    start = new_game(1, WORLD)
    with pytest.raises(Refused, match="unknown_shelf"):
        apply(start, FindClue("nowhere"), WORLD)
    with pytest.raises(Refused, match="no_clue"):
        apply(start, FindClue("front"), WORLD)


def test_seeing_the_clue_writes_its_entry_once_and_spends_nothing() -> None:
    start = new_game(1, WORLD)
    assert start.clues == () and ENTRY not in [x for x, _ in start.learned]
    seen = apply(start, FindClue("ebba"), WORLD)
    assert seen.clues == (("ebba", start.day),) and [x for x, _ in seen.learned if x == ENTRY] == [ENTRY]
    assert (seen.slot, seen.day, seen.hours_left) == (start.slot, start.day, start.hours_left)
    again = apply(seen, FindClue("ebba"), WORLD)
    assert (again.clues, again.learned) == (seen.clues, seen.learned)


def test_the_view_says_found_and_the_entry_stands_on_ebbas_page_from_the_first_morning() -> None:
    start = new_game(1, WORLD)
    assert [(v.id, v.found) for v in shelves_view(start, LIBRARY.content)] == [("front", False), ("ebba", False)]
    [page] = grimoire_view(start, WORLD, NAMED).customers
    assert (page.villager.id, [e.id for e in page.entries]) == ("ebba", ["ebba_sat_up"]), "her page is open before anyone has come in"
    seen = apply(apply(start, FindClue("ebba"), WORLD), FindClue("ebba"), WORLD)
    assert [(v.id, v.found) for v in shelves_view(seen, LIBRARY.content)] == [("front", False), ("ebba", True)]
    [page] = grimoire_view(seen, WORLD, NAMED).customers
    assert [e.id for e in page.entries] == ["ebba_sat_up", ENTRY]


def test_an_entry_keyed_on_a_shelf_with_no_clue_or_no_shelf_is_caught() -> None:
    content = LIBRARY.content
    for shelf in ("front", "nowhere"):
        entry = Entry("x", ("villager", "ebba"), "mine", "fact", "t", Found(shelf), None, "draft")
        broken = replace(content, grimoire=Grimoire(content.grimoire.tags, (*content.grimoire.entries, entry)))
        found = {(p.where, p.reason) for p in check_grimoire(broken, {}, {})}
        assert (f"grimoire.entries[{len(content.grimoire.entries)}].learned.clue", "unknown_id") in found
