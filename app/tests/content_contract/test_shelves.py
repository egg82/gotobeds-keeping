"""The arranging shelves (`engine/content/shelves.py`, `api/views/front.py`): the format refuses a shelf that cannot be
put in order or is found already in it, the checks catch a clue line that does not exist, and the view lists the jars
as the shelf is found, each with the place it belongs at, and the clue's lines only on a shelf that holds one."""
from dataclasses import replace
from typing import Any

import pytest

from gotobeds_app.api.views.front import shelves_view
from gotobeds_app.content import load_content
from gotobeds_app.content.checks import check_content
from gotobeds_app.engine import ContentFormatError, new_game
from gotobeds_app.engine.content.shelves import Jar, Shelf, shelves_from_data

JARS = [{"id": j, "label": j.title(), "icon": f"jar_{j}"} for j in ("rue", "tansy", "yarrow")]


def shelf(**over: Any) -> dict[str, Any]:
    return {"shelves": [{"id": "s", "name": "A shelf", "jars": JARS, "start": [2, 0, 1], "source": "draft", **over}],
            "source": "draft"}


def test_the_format_reads_a_shelf_in_its_own_order_with_where_it_is_found() -> None:
    [got] = shelves_from_data(shelf(clue=["l1"]))
    assert got == Shelf("s", "A shelf", tuple(Jar(j["id"], j["label"], j["icon"]) for j in JARS), (2, 0, 1), ("l1",), "draft")
    assert shelves_from_data(shelf())[0].clue == ()


@pytest.mark.parametrize(("over", "where", "reason"), [
    ({"start": [0, 1, 2]}, "shelves[0].start", "in_order"),
    ({"start": [0, 0, 1]}, "shelves[0].start", "not_a_permutation"),
    ({"start": [2, 0]}, "shelves[0].start", "not_a_permutation"),
    ({"start": [2, 0, True]}, "shelves[0].start", "not_a_permutation"),
    ({"jars": JARS[:2], "start": [1, 0]}, "shelves[0].jars", "bad_value"),
    ({"jars": [JARS[0], JARS[0], JARS[1]]}, "shelves[0].jars[1].id", "duplicate_id"),
    ({"clue": []}, "shelves[0].clue", "bad_value"),
])
def test_the_format_refuses_a_shelf_it_cannot_honour(over: dict[str, Any], where: str, reason: str) -> None:
    with pytest.raises(ContentFormatError) as e:
        shelves_from_data(shelf(**over))
    assert (e.value.where, e.value.reason) == (where, reason)


def test_a_clue_naming_no_line_is_caught_and_a_shipped_clue_line_counts_as_heard() -> None:
    library = load_content()
    content = library.content
    assert check_content(content, library.calendar, library.cases) == ()
    ebba = next(s for s in content.shelves if s.clue)
    broken = replace(content, shelves=(replace(ebba, clue=("nowhere",)),))
    found = {(p.where, p.reason) for p in check_content(broken, library.calendar, library.cases)}
    assert ("shelves[0].clue[0]", "unknown_id") in found
    assert any(p[1] == "unused_line" for p in found), "a clue line no shelf names is unused"


def test_the_view_lists_jars_as_found_with_their_marks_and_a_clue_only_where_one_is_held() -> None:
    library = load_content()
    content = library.content
    views = shelves_view(new_game(1, library.world()), content)
    for view, s in zip(views, content.shelves, strict=True):
        assert [j.mark for j in view.jars] == list(s.start)
        assert [j.id for j in sorted(view.jars, key=lambda j: j.mark)] == [j.id for j in s.jars]
        assert [line.id for line in view.clue] == list(s.clue)
    assert [bool(v.clue) for v in views] == [False, True]
