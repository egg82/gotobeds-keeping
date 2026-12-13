"""A done slot's closing vignette (`engine/counter/idle.py`): ending a front-room slot with nothing more in it draws a
vignette through Chance, one in every `off_one_in` an off one, from its season's pool; it changes nothing but the draw
counts, so replay says the same thing at the same slot. A wait only spends hours. The calendar runs from 1 January with a cold half and a warm half."""
from collections import Counter
from dataclasses import replace
from typing import Any

import pytest

from gotobeds_app.content import load_content
from gotobeds_app.content.checks import check_content
from gotobeds_app.content.idle.checks import HELD_UNPLAYED
from gotobeds_app.engine import (NO_CONTENT, ContentFormatError, Days, EndSlot, Idle, PlayedDay, Refused, Scene, Slot,
                                 State, Vignette, Wait, World, apply, calendar_from_data, closing, counter, new_game, replay,
                                 slot_done)
from gotobeds_app.engine.content import idle_from_data

SEASONS: list[dict[str, Any]] = [{"id": "cold", "when": {"each_year": [{"from": "01-01", "to": "06-30"}]}},
           {"id": "warm", "when": {"each_year": [{"from": "07-01", "to": "12-31"}]}}]
WARM_DAY = 200


def _calendar(seasons: list[dict[str, Any]] = SEASONS):
    return calendar_from_data({"first_day": "2026-01-01", "feasts": [], "events": [], "seasons": seasons,
                               "moon": {"source": "none", "phases": []}})


VIGNETTES = (Vignette("p1", "l_p1", False, None, "draft"), Vignette("p2", "l_p2", False, None, "draft"),
             Vignette("c1", "l_c1", False, "cold", "draft"), Vignette("w1", "l_w1", False, "warm", "draft"),
             Vignette("o1", "l_o1", True, None, "draft"), Vignette("o2", "l_o2", True, None, "draft"))
IDLE = Idle(4, VIGNETTES, "draft")


def world(idle: Idle | None = IDLE, beats: tuple[str, ...] = ()) -> World:
    days = Days((PlayedDay(1, {Slot.MORNING: beats, Slot.AFTERNOON: (), Slot.NIGHT: ()}, False, "draft"),), ())
    scenes = tuple(Scene(b, (), (), "draft") for b in beats)
    return World(_calendar(), replace(NO_CONTENT, idle=idle, days=days, scenes=scenes))


def at(day: int = 1, slot: Slot = Slot.MORNING, hours: int = 4, seed: int = 3) -> State:
    return State(seed=seed, day=day, slot=slot, hours_left=hours, turn=0)


def said(state: State, w: World, n: int) -> tuple[list[Vignette], State]:
    """The vignettes `n` done slots close on, each ended from the same slot with the draws carried on."""
    out: list[Vignette] = []
    for _ in range(n):
        v = closing(state, w)
        assert v is not None
        out.append(v)
        state = replace(state, draws=apply(state, EndSlot(), w).draws)
    return out, state


@pytest.mark.parametrize("seed", [0, 1, 7, 2026])
def test_each_run_of_off_one_in_closings_holds_exactly_one_off_vignette(seed: int) -> None:
    got, _ = said(at(seed=seed), world(), 4 * 6)
    blocks = [got[i:i + 4] for i in range(0, len(got), 4)]
    assert [sum(v.off for v in b) for b in blocks] == [1] * 6


def told(state: State, w: World, n: int) -> tuple[list[Vignette], State]:
    """As `said`, carrying `State.said` on as well as the draws."""
    out: list[Vignette] = []
    for _ in range(n):
        v = closing(state, w)
        assert v is not None
        out.append(v)
        after = apply(state, EndSlot(), w)
        state = replace(state, draws=after.draws, said=after.said)
    return out, state


def test_a_pool_comes_round_before_a_vignette_repeats_and_keeps_to_its_season() -> None:
    cold, _ = told(at(), world(), 40)
    plain = [v.id for v in cold if not v.off]
    assert set(plain) == {"p1", "p2", "c1"}, "a cold day never says a warm vignette"
    assert all(len(set(plain[i:i + 3])) == 3 for i in range(0, len(plain) - 2, 3))
    warm, _ = told(at(day=WARM_DAY), world(), 20)
    assert {v.id for v in warm if not v.off} == {"p1", "p2", "w1"}


@pytest.mark.parametrize("seed", range(8))
def test_a_vignette_said_this_year_is_not_drawn_again_until_every_one_the_day_can_say_has_been(seed: int) -> None:
    cold, state = told(at(seed=seed), world(), 8)
    assert {v.id for v in cold if not v.off}.issuperset({"p1", "p2", "c1"})
    warm, _ = told(replace(state, day=WARM_DAY), world(), 4)
    assert [v.id for v in warm if not v.off][0] == "w1", "an any-season line said in the cold waits for the warm one"


@pytest.mark.parametrize("seed", range(8))
def test_the_draw_takes_the_seasons_own_unsaid_vignettes_before_any_unsaid_any_season_one(seed: int) -> None:
    got, state = told(at(seed=seed), world(), 8)
    plain = [v.id for v in got if not v.off]
    assert plain[0] == "c1", "the cold's own line comes before p1 and p2"
    assert set(plain[1:3]) == {"p1", "p2"}
    warm, _ = told(replace(state, day=WARM_DAY), world(), 4)
    assert [v.id for v in warm if not v.off][0] == "w1"


def test_ending_a_done_slot_says_what_closing_named_and_replay_says_it_again() -> None:
    w = world()
    log = [EndSlot(), Wait(1), EndSlot(), EndSlot(), EndSlot()]
    live: list[Vignette | None] = []
    state = new_game(11, w)
    for c in log:
        live.append(closing(state, w) if isinstance(c, EndSlot) else None)
        state = apply(state, c, w)
    assert [v is not None for v in live] == [True, False, True, False, True]  # the night closes on nothing
    assert state == replay(11, log, w)
    orders = {tuple(v.id for v in said(at(seed=s), w, 8)[0]) for s in range(20)}
    assert len(orders) > 5, "the seed decides the order"


def test_ending_a_done_slot_changes_nothing_a_plain_end_does_not_but_the_draw_counts_and_what_was_said() -> None:
    before = at(hours=2)
    drawn, plain = apply(before, EndSlot(), world()), apply(before, EndSlot(), world(None))
    assert replace(drawn, draws=(), said=()) == plain
    assert dict(drawn.draws)["idle.off"] == 1
    v = closing(before, world())
    assert v is not None and drawn.said == ((v.id, v.line, 1),)


def test_a_slot_is_done_only_with_nobody_at_the_counter_and_closes_on_a_vignette_only_in_the_front_room() -> None:
    assert slot_done(at(), world()) and closing(at(slot=Slot.AFTERNOON), world()) is not None
    night = at(slot=Slot.NIGHT, hours=6)
    assert slot_done(night, world()) and closing(night, world()) is None and apply(night, EndSlot(), world()).draws == ()
    assert closing(at(), world(None)) is None
    with_visitor = world(beats=("visitor",))
    assert counter(at(), with_visitor) == "visitor" and not slot_done(at(), with_visitor)
    assert closing(at(), with_visitor) is None and apply(at(), EndSlot(), with_visitor).draws == ()


def test_a_wait_spends_its_hours_and_nothing_else() -> None:
    w = world()
    after = apply(at(hours=4), Wait(3), w)
    assert replace(after, turn=0) == at(hours=1)
    assert apply(after, Wait(1), w).slot is Slot.MORNING, "spending the last hour leaves the slot for ending"
    with pytest.raises(Refused, match="not_enough_hours"):
        apply(after, Wait(2), w)


def test_the_format_reads_defaults_and_refuses_what_it_cannot_honour() -> None:
    idle = idle_from_data({"off_one_in": 5, "source": "draft", "vignettes": [
        {"id": "a", "line": "la", "source": "draft"}, {"id": "b", "line": "lb", "off": True, "season": "cold", "source": "draft"}]})
    assert idle == Idle(5, (Vignette("a", "la", False, None, "draft"), Vignette("b", "lb", True, "cold", "draft")), "draft")
    one = {"id": "a", "line": "la", "source": "draft"}
    cases: tuple[tuple[dict[str, Any], str, str], ...] = (
        ({"off_one_in": 1, "source": "draft", "vignettes": [one]}, "off_one_in", "bad_value"),
        ({"off_one_in": 3, "source": "draft", "vignettes": []}, "vignettes", "bad_value"),
        ({"off_one_in": 3, "source": "draft", "vignettes": [one, one]}, "vignettes[1].id", "duplicate_id"),
        ({"off_one_in": 3, "source": "draft", "vignettes": [{**one, "rate": 2}]}, "vignettes[0].rate", "unknown_field"),
    )
    for data, where, reason in cases:
        with pytest.raises(ContentFormatError) as e:
            idle_from_data(data)
        assert (e.value.where, e.value.reason) == (where, reason)


def test_a_window_holds_a_bag_vignette_from_its_from_day_to_its_to_day_and_the_format_checks_its_order() -> None:
    idle = idle_from_data({"off_one_in": 2, "source": "draft", "vignettes": [
        {"id": "a", "line": "la", "source": "draft"}, {"id": "w", "line": "lw", "from_day": 3, "to_day": 5, "source": "draft"},
        {"id": "t", "line": "lt", "to_day": 1, "source": "draft"}]})
    assert [[v.id for v in idle.pool(False, None, d)] for d in (1, 2, 3, 5, 6)] == [["a", "t"], ["a"], ["a", "w"], ["a", "w"], ["a"]]
    assert [v.id for v in idle.pool(False, None)] == ["a", "w", "t"], "with no day, every vignette of the season"
    for window in ({"from_day": 5, "to_day": 4}, {"to_day": 0}):
        with pytest.raises(ContentFormatError) as e:
            idle_from_data({"off_one_in": 2, "source": "draft", "vignettes": [{"id": "w", "line": "lw", "source": "draft", **window}]})
        assert (e.value.where, e.value.reason) == ("vignettes[0].to_day", "bad_value")


def test_the_checks_name_the_first_day_whose_windows_leave_a_season_without_a_plain_vignette() -> None:
    idle = Idle(4, (Vignette("c", "l_c", False, "cold", "draft", from_day=3, to_day=40), Vignette("w", "l_w", False, "warm", "draft"),
                    Vignette("o", "l_o", True, None, "draft")), "draft")
    found = {(p.where, p.reason) for p in check_content(replace(NO_CONTENT, idle=idle), _calendar(), {})}
    assert {w for w, r in found if r == "empty_pool"} == {"idle.plain.cold.day1", "idle.plain.cold.day41"}


def test_the_checks_name_a_window_that_holds_no_played_day_of_the_vignettes_season() -> None:
    idle = Idle(4, (Vignette("c", "l_c", False, "cold", "draft", from_day=3, to_day=40), Vignette("w", "l_w", False, "warm", "draft"),
                    Vignette("late", "l_late", False, "cold", "draft", from_day=200, to_day=210),
                    Vignette("skipped", "l_skipped", False, "cold", "draft", from_day=11, to_day=14),
                    Vignette("o", "l_o", True, None, "draft")), "draft")
    days = Days(played=tuple(PlayedDay(d, {s: () for s in Slot}, False, "draft") for d in (5, 10, 15, 205)), unplaced=(), riding=())
    found = {(p.where, p.reason) for p in check_content(replace(NO_CONTENT, idle=idle, days=days), _calendar(), {})}
    assert {w for w, r in found if r == "no_played_day"} == {"idle.vignettes[2].window", "idle.vignettes[3].window"}


def test_every_held_unplayed_window_is_still_unplayed() -> None:
    library = load_content()
    idle = library.content.idle
    assert idle is not None and HELD_UNPLAYED
    played = {d.day for d in library.content.days.played}
    for v in (v for v in idle.vignettes if v.id in HELD_UNPLAYED):
        assert v.from_day is not None and v.to_day is not None
        assert not any(v.from_day <= d <= v.to_day and v.season == library.calendar.facts(d).season for d in played), v.id


def test_the_checks_name_unknown_ids_and_every_season_left_without_a_kind() -> None:
    idle =Idle(4, (Vignette("x", "nope", False, "spring", "draft"), Vignette("o", "nope", True, None, "draft")), "draft")
    found = Counter((p.where, p.reason) for p in check_content(replace(NO_CONTENT, idle=idle), _calendar(), {}))
    assert found[("idle.vignettes[0].line", "unknown_id")] == 1
    assert found[("idle.vignettes[0].season", "unknown_id")] == 1
    assert found[("idle.plain.cold", "empty_pool")] == 1 and found[("idle.plain.warm", "empty_pool")] == 1
    assert not any(where.startswith("idle.off.") for where, _ in found)
