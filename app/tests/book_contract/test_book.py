"""The account book as content: its format, its checks against the villagers and scenes, and who a save has met."""
from dataclasses import replace

import pytest

from gotobeds_app.services import shipped
from gotobeds_app.content.book_checks import check_book
from gotobeds_app.engine import ContentFormatError, Open, Slot, State, book_from_data, endings_from_data, met
from tests.content_contract.build import Data, calendar, content, data, listing


def page(villager: str, **extra: object) -> Data:
    return {"villager": villager, "trades": "Mint for balm.", "history": ["Lives by the dyke."], "ebba": [], "source": "draft",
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


def test_a_book_parses_with_its_opening_and_pages() -> None:
    book = book_from_data({"opening": opening(), "pages": [page("ann", ebba=["Ann. Two spoons."]), page("bo")]})
    assert book.opening is not None and (book.opening.scene, book.opening.label) == ("first", "Ann. Two spoons.")
    assert [(p.villager, p.ebba) for p in book.pages] == [("ann", ("Ann. Two spoons.",)), ("bo", ())]
    assert book_from_data({"pages": []}).opening is None
    assert book.opening.went == (3, 9) and [e.line for e in book.opening.ebba] == ["5 March. Her last entry."]
    assert book.opening.unwritten == ("9 March.", "10 March.", "11 March.")


@pytest.mark.parametrize(("raw", "where", "reason"), [
    ({"pages": [page("ann"), page("ann")]}, "pages[1].villager", "duplicate_id"),
    ({"pages": [page("ann", history=[])]}, "pages[0].history", "bad_value"),
    ({"pages": [{**page("ann"), "ebba": "one"}]}, "pages[0].ebba", "bad_type"),
    ({"pages": [], "opening": {**opening(), "ebba": []}}, "opening.ebba", "bad_value"),
    ({"pages": [], "opening": {**opening(), "ebba": ["5 March. Dated in its text."]}}, "opening.ebba[0]", "bad_type"),
    ({"pages": [], "opening": {**opening(), "went": "03-32"}}, "opening.went", "bad_value"),
    ({"pages": [], "opening": {**opening(), "ebba": [{"on": "2025-03-05", "text": "x"}]}}, "opening.ebba[0].on", "bad_value"),
    ({"pages": [], "opening": {k: v for k, v in opening().items() if k != "label"}}, "opening.label", "missing_field"),
    ({"pages": [], "cover": "red"}, "cover", "unknown_field"),
])
def test_a_malformed_book_names_its_first_fault(raw: Data, where: str, reason: str) -> None:
    with pytest.raises(ContentFormatError) as caught:
        book_from_data(raw)
    assert (caught.value.where, caught.value.reason) == (where, reason)


def test_content_without_a_book_reads_an_empty_one() -> None:
    c = content(data())
    assert c.book.opening is None and c.book.pages == ()
    assert check_book(c, calendar()) == ()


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
    (["03-10"], [0]),
    (["03-05", "12-31", "03-11"], [1, 2]),
    (["01-01", "02-28"], []),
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


def test_each_line_of_the_opening_names_its_backdrop() -> None:
    d = with_book(data(), [page("ann"), page("bo")], opening())
    c = content(d)
    assert check_book(c, calendar()) == ()
    bare = replace(c, lines=tuple(replace(ln, backdrop=None) if ln.id == "first_line" else ln for ln in c.lines))
    assert [(p.where, p.reason) for p in check_book(bare, calendar())] == [("book.opening.lines[0]", "missing_backdrop")]


def test_the_news_line_is_a_line_of_the_openings_scene() -> None:
    d = with_book(data(), [page("ann"), page("bo")], opening())
    d["book"]["opening"]["news"] = "scene_line"
    assert [(p.where, p.reason) for p in check_book(content(d), calendar())] == [("book.opening.news", "unknown_id")]


def test_a_backdrop_is_the_counter_or_the_window() -> None:
    d = with_book(data(), [page("ann"), page("bo")], opening())
    next(ln for ln in d["lines"] if ln["id"] == "first_line")["backdrop"] = "cellar"
    with pytest.raises(ContentFormatError) as e:
        content(d)
    assert (e.value.where, e.value.reason) == ("lines[8].backdrop", "bad_value")


def test_a_scene_in_the_shops_voice_alone_needs_no_cast() -> None:
    d = data()
    d["scenes"][0]["cast"] = []
    d["lines"][-1]["speaker"] = "shop"
    assert listing(d) == []


def test_a_villager_is_met_once_a_beat_with_them_has_gone_behind() -> None:
    c = content(data())
    fresh = State(seed=1, day=1, slot=Slot.MORNING, hours_left=4, turn=1)
    assert met(fresh, c) == frozenset()
    assert met(State(seed=1, day=1, slot=Slot.MORNING, hours_left=4, turn=2, ledger=(Open("ann_visit", 6),)), c) == {"ann"}
    assert met(State(seed=1, day=1, slot=Slot.MORNING, hours_left=4, turn=2, results=(("bo_visit", "left"),)), c) == {"bo"}
    assert met(State(seed=1, day=1, slot=Slot.MORNING, hours_left=4, turn=2, results=(("dusk", "seen"),)), c) == {"ann", "bo"}


def test_the_shipped_book_has_a_page_for_every_villager_and_an_opening_in_the_shops_voice() -> None:
    lib = shipped()
    c = lib.content
    assert {p.villager for p in c.book.pages} == {v.id for v in c.villagers}
    assert c.book.opening is not None
    scene = next(s for s in c.scenes if s.id == c.book.opening.scene)
    speakers = {ln.speaker for ln in c.lines if ln.id in scene.lines}
    assert scene.cast == () and speakers == {"shop"} and len(scene.lines) == 5
    assert {ln.backdrop for ln in c.lines if ln.id in scene.lines} == {"counter", "window"}
