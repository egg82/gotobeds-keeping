"""Ebba's list headed "if nobody minded" (`engine/standing/blank_list.py`): names written once, one per patron, in the
order written; the shopkeeper's line last; and the Saturday reading after a name moves (`engine/marsh/hold.py`), so
the Assessor steps back one."""
from dataclasses import replace

from gotobeds_app.content import check_grimoire
from gotobeds_app.engine.standing import blank_list
from gotobeds_app.engine.standing.blank_list import written_on
from gotobeds_app.engine import (NO_CONTENT, Entry, Grimoire, Serve, State, Villager, When, World, apply, chalk,
                                 content_from_data, hold_band, level_now, list_lines, list_names, sticks_next)

from tests.grimoire_contract import build as gb
from tests.marsh_contract import test_assessor as ta
from tests.marsh_contract.build import calendar, on
from tests.visits_contract import build as vb


def _name(ident: str, patron: str) -> Entry:
    return Entry(ident, ("list", patron), "mine", "fact", patron.title(), When("x", ("seen",)), None, "draft")


PATRONS = tuple(Villager(v, v.title(), "patron", None, "draft") for v in ("bryony", "abner", "lettice"))
LIST = Grimoire(entries=(_name("bryony_a", "bryony"), _name("bryony_b", "bryony"), _name("abner", "abner"),
                         _name("lettice", "lettice")))


def world(base: World | None = None) -> World:
    cal = calendar() if base is None else base.calendar
    content = NO_CONTENT if base is None else base.content
    regular = Villager("hob", "Hob", "regular", None, "draft")
    return World(cal, replace(content, villagers=(*PATRONS, regular), grimoire=LIST))


def written(state: State, *entries: tuple[str, int]) -> State:
    return replace(state, learned=(("not_on_list", 1), *entries))


def test_names_go_down_in_the_order_written_one_per_patron_whichever_entry_wrote_it() -> None:
    w = world()
    state = written(on(30), ("lettice", 3), ("bryony_b", 5), ("bryony_a", 9), ("abner", 12))
    assert [(n.patron, n.entry, n.day) for n in list_names(state, w)] == [
        ("lettice", "lettice", 3), ("bryony", "bryony_b", 5), ("abner", "abner", 12)]
    assert list_names(on(30), w) == ()


def test_the_list_has_a_line_per_patron_and_the_shopkeepers_last() -> None:
    assert list_lines(world()) == len(PATRONS) + 1


def test_the_beat_that_lets_go_writes_the_name_through_the_grimoire() -> None:
    w = gb.world({**gb.entry("wilf_lets_go", {"beat": "d_plain", "is": ["cured_a"]}), "about": {"list": "wilf"}})
    after = apply(vb.to_counter(vb.start(w), w, "d_plain"), Serve("d_plain", "c1", "r1"), w)
    assert [(n.patron, n.entry) for n in list_names(after, w)] == [("wilf", "wilf_lets_go")]


def test_a_name_belongs_to_a_patron_and_is_always_written_by_something() -> None:
    data = gb.content_data([{**gb.entry("ok", {"beat": "d_plain", "is": ["cured_a"]}), "about": {"list": "wilf"}},
                            {**gb.entry("hob", {"beat": "d_plain", "is": ["cured_a"]}), "about": {"list": "hob"}},
                            {**gb.entry("never"), "about": {"list": "wilf"}}])
    data["villagers"].append({"id": "hob", "name": "Hob", "role": "regular", "source": "draft"})
    assert [(p.where, p.reason) for p in check_grimoire(content_from_data(data), {}, {})] == [
        ("grimoire.entries[1].about.list", "not_patron"), ("grimoire.entries[2].learned", "missing_field")]


def _last(state: State, w: World) -> tuple[int, bool]:
    mark = chalk(state, w)
    assert mark is not None
    return mark.shown[-1].inches, mark.shown[-1].stuck


def test_the_reading_after_a_name_moves_whatever_the_weeks_workings() -> None:
    w = world()
    busy = on(6, keepings=(1, 2, 3))
    assert _last(busy, w) == (50, True)
    assert _last(written(busy, ("abner", 4)), w) == (52, False)
    later = on(13, keepings=(1, 2, 3, 8))
    assert _last(written(later, ("abner", 6)), w) == (52, False), "a name on the reading's own day counts for the next"
    mark = chalk(written(later, ("abner", 6)), w)
    assert mark is not None and mark.shown[-2].stuck, "and the busy week it ended still sticks"


def test_the_preview_counts_a_name_already_written_this_week() -> None:
    w = world()
    assert sticks_next(on(3), w, 1) is True
    assert sticks_next(written(on(3), ("lettice", 2)), w, 1) is False
    assert sticks_next(written(on(3), ("hob_not_a_name", 2)), w, 1) is True


def test_the_assessor_steps_back_one_for_the_week_a_name_was_written() -> None:
    w = world(ta.world())
    state = on(27, ta.STUCK_FOUR)
    assert level_now(state, w) == 4
    assert level_now(written(state, ("bryony_a", 23)), w) == 2, "day 27's reading moves: up three, then back one"


def test_content_keys_on_how_many_names_are_written_through_the_hold() -> None:
    w = world()
    assert hold_band(on(30), w, "names") == "none"
    assert hold_band(written(on(30), ("bryony_a", 3), ("bryony_b", 4)), w, "names") == "one"
    assert hold_band(written(on(30), ("bryony_a", 3), ("abner", 4), ("lettice", 5)), w, "names") == "three"


def test_the_names_kept_for_a_state_are_never_handed_to_the_next() -> None:
    w = world()
    before = written(on(30), ("lettice", 3))
    after = written(on(30), ("lettice", 3), ("abner", 7))
    assert [n.patron for n in list_names(before, w)] == ["lettice"] and written_on(before, w) == {3}
    assert [n.patron for n in list_names(after, w)] == ["lettice", "abner"] and written_on(after, w) == {3, 7}
    assert [n.patron for n in list_names(before, w)] == ["lettice"] and written_on(before, w) == {3}
    blank_list._names_kept.of(before, w)[None] = ()  # planted: a reading kept for another state
    blank_list._days_kept.of(before, w)[None] = frozenset()
    assert [n.patron for n in list_names(after, w)] == ["lettice", "abner"] and written_on(after, w) == {3, 7}
    assert list_names(before, w) == () and written_on(before, w) == frozenset()  # the control: the planted one is read
