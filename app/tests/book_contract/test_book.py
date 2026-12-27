"""The account book as content: its format, and its checks against the villagers and scenes."""
from dataclasses import replace

import pytest

from gotobeds_app.content.book_checks import check_book
from gotobeds_app.engine import ContentFormatError, book_from_data, endings_from_data
from tests.content_contract.build import Data, calendar, content, data, listing


def page(villager: str, **extra: object) -> Data:
    return {"villager": villager, "trades": "Mint for balm.", "ebba": [], "source": "draft",
            **extra}


def opening(scene: str = "first") -> Data:
    return {"scene": scene, "went": "03-09", "ebba": [{"on": "03-05", "text": "Her last entry."}], "news": "first_line", "blank": 3, "label": "Ann. Two spoons.",
            "source": "design"}


def with_book(d: Data, pages: list[Data], start: Data | None = None) -> Data:
    d["book"] = {"pages": pages, **({"opening": start} if start is not None else {})}
    if start is not None:
        d["lines"].append({"id": "first_line", "speaker": "shop", "mood": "neutral", "source": "draft", "backdrop": "counter",
                           "text": "You came."})
        d["scenes"].append({"id": "first", "cast": [], "lines": ["first_line"], "source": "design"})
    return d


@pytest.mark.parametrize(("raw", "where", "reason"), [
    ({"pages": [page("ann"), page("ann")]}, "pages[1].villager", "duplicate_id"),
    ({"pages": [{**page("ann"), "ebba": "one"}]}, "pages[0].ebba", "bad_type"),
    ({"pages": [], "opening": {**opening(), "went": "03-32"}}, "opening.went", "bad_value"),
    ({"pages": [], "opening": {**opening(), "ebba": [{"on": "2025-03-05", "text": "x"}]}}, "opening.ebba[0].on", "bad_value"),
])
def test_a_malformed_book_names_its_first_fault(raw: Data, where: str, reason: str) -> None:
    with pytest.raises(ContentFormatError) as caught:
        book_from_data(raw)
    assert (caught.value.where, caught.value.reason) == (where, reason)


def test_the_remedy_a_page_names_must_be_a_remedy_of_the_content() -> None:
    c = content(with_book(data(), [page("ann", remedy="no_such_remedy"), page("bo")]))
    assert [(p.where, p.reason) for p in check_book(c, calendar())] == [("book.pages[0].remedy", "unknown_id")]


def test_every_villager_needs_a_page_once_the_book_has_any() -> None:
    c = content(with_book(data(), [page("ann")]))
    assert [(p.where, p.reason) for p in check_book(c, calendar())] == [("villagers[1]", "missing_page")]
    c = content(with_book(data(), [page("ann"), page("bo"), page("cy")]))
    assert [(p.where, p.reason) for p in check_book(c, calendar())] == [("book.pages[2].villager", "unknown_id")]


def ledgered(*ons: str) -> Data:
    start = {**opening(), "ebba": [{"on": on, "text": "Hers."} for on in ons]}
    return with_book(data(), [page("ann"), page("bo")], start)


@pytest.mark.parametrize(("ons", "late"), [
    (["01-02", "03-08", "03-09"], []),
    (["03-05", "12-31", "03-10"], [1, 2]),
])
def test_no_ebba_entry_is_dated_after_the_day_she_walked_out(ons: list[str], late: list[int]) -> None:
    found = check_book(content(ledgered(*ons)), calendar())
    assert [(p.where, p.reason) for p in found] == [(f"book.opening.ebba[{i}].on", "after_went") for i in late]


def test_the_everyone_else_figure_moves_on_the_anniversary_of_the_day_she_walked_out() -> None:
    def ending(day: int) -> Data:
        return {"day": 5, "source": "draft", "endings": [{"id": "all_right", "kind": "everyone_else", "patrons": [],
                                                           "figures": [{"who": "ebba", "day": day, "post": None}], "card": "c", "fates": [],
                                                           "source": "draft"}]}
    c = content(ledgered("03-05"))
    ninth = (calendar().first_day.replace(month=3, day=9) - calendar().first_day).days + 1
    assert check_book(replace(c, endings=endings_from_data(ending(ninth))), calendar()) == ()
    found = check_book(replace(c, endings=endings_from_data(ending(ninth + 2))), calendar())
    assert [(p.where, p.reason) for p in found] == [("endings.endings[0].figures[0].day", "not_went_day")]


def test_the_opening_places_its_scene() -> None:
    d = with_book(data(), [page("ann"), page("bo")], opening())
    assert listing(d) == []
    d["days"]["unplaced"].append({"beat": "first", "week": 1, "source": "draft"})
    assert ("scenes[1]", "placed_twice", ()) in listing(d)
    d = with_book(data(), [page("ann"), page("bo")], opening("nowhere"))
    assert ("book.opening.scene", "unknown_id", ()) in listing(d)
    assert ("scenes[1]", "unplaced", ()) in listing(d)
