"""Waiting in the front room (`engine/counter/idle.py`): a wait draws a vignette through Chance, one in every
`off_one_in` an off one, from its season's pool; it changes nothing but the hours and the draw counts, so replay says
the same thing at the same wait. The calendar runs from 1 January with a cold half and a warm half."""
from collections import Counter
from dataclasses import replace
from typing import Any

import pytest

from gotobeds_app.content.checks import check_content
from gotobeds_app.engine import (IDLE_HOURS, NO_CONTENT, ContentFormatError, Days, EndSlot, Idle, PlayedDay, Refused,
                                 Scene, Sit, Slot, State, Vignette, Wait, World, apply, calendar_from_data, counter, idles,
                                 new_game, preview_end_slot, replay, sit_end, vignette)
from gotobeds_app.engine.content import idle_from_data

SEASONS: list[dict[str, Any]] = [{"id": "cold", "when": {"each_year": [{"from": "01-01", "to": "06-30"}]}},
           {"id": "warm", "when": {"each_year": [{"from": "07-01", "to": "12-31"}]}}]
WARM_DAY = 200


def _calendar(seasons: list[dict[str, Any]] = SEASONS):
    return calendar_from_data({"first_day": "2026-01-01", "feasts": [], "events": [], "seasons": seasons,
                               "moon": {"source": "none", "phases": []}})


VIGNETTES = (Vignette("p1", "l_p1", "window", False, None, "draft"), Vignette("p2", "l_p2", "window", False, None, "draft"),
             Vignette("c1", "l_c1", "window", False, "cold", "draft"), Vignette("w1", "l_w1", "window", False, "warm", "draft"),
             Vignette("o1", "l_o1", "window", True, None, "draft"), Vignette("o2", "l_o2", "window", True, None, "draft"))
IDLE = Idle(4, VIGNETTES, "draft")


def world(idle: Idle | None = IDLE, beats: tuple[str, ...] = ()) -> World:
    days = Days((PlayedDay(1, {Slot.MORNING: beats, Slot.AFTERNOON: (), Slot.NIGHT: ()}, False, "draft"),), ())
    scenes = tuple(Scene(b, (), (), "draft") for b in beats)
    return World(_calendar(), replace(NO_CONTENT, idle=idle, days=days, scenes=scenes))


def at(day: int = 1, slot: Slot = Slot.MORNING, hours: int = 4, seed: int = 3) -> State:
    return State(seed=seed, day=day, slot=slot, hours_left=hours, turn=0)


def said(state: State, w: World, n: int) -> tuple[list[Vignette], State]:
    out: list[Vignette] = []
    for _ in range(n):
        v = vignette(state, w)
        assert v is not None
        out.append(v)
        state = replace(apply(state, Wait(1), w), hours_left=4)
    return out, state


@pytest.mark.parametrize("seed", [0, 1, 7, 2026])
def test_each_run_of_off_one_in_waits_holds_exactly_one_off_vignette(seed: int) -> None:
    got, _ = said(at(seed=seed), world(), 4 * 6)
    blocks = [got[i:i + 4] for i in range(0, len(got), 4)]
    assert [sum(v.off for v in b) for b in blocks] == [1] * 6


def test_a_pool_comes_round_before_a_vignette_repeats_and_keeps_to_its_season() -> None:
    cold, _ = said(at(), world(), 40)
    plain = [v.id for v in cold if not v.off]
    assert set(plain) == {"p1", "p2", "c1"}, "a cold day never says a warm vignette"
    assert all(len(set(plain[i:i + 3])) == 3 for i in range(0, len(plain) - 2, 3))
    warm, _ = said(at(day=WARM_DAY), world(), 20)
    assert {v.id for v in warm if not v.off} == {"p1", "p2", "w1"}


def test_the_wait_says_what_vignette_named_and_replay_says_it_again() -> None:
    w = world()
    log = [Wait(1), Wait(1), Wait(1), EndSlot(), Wait(1), Wait(2)]
    live: list[Vignette | None] = []
    state = new_game(11, w)
    for c in log:
        live.append(vignette(state, w) if isinstance(c, Wait) else None)
        state = apply(state, c, w)
    again: list[Vignette | None] = []
    s2 = new_game(11, w)
    for c in log:
        again.append(vignette(s2, w) if isinstance(c, Wait) else None)
        s2 = apply(s2, c, w)
    assert live == again and state == replay(11, log, w)
    orders = {tuple(v.id for v in said(at(seed=s), w, 8)[0]) for s in range(20)}
    assert len(orders) > 5, "the seed decides the order"


def test_a_wait_changes_only_the_hours_and_the_draw_counts() -> None:
    w = world()
    before = at(hours=4)
    after = apply(before, Wait(3), w)
    assert replace(after, draws=(), turn=0) == replace(before, hours_left=1)
    assert dict(after.draws)["idle.off"] == 1
    with pytest.raises(Refused, match="not_enough_hours"):
        apply(after, Wait(2), w)


def test_a_night_wait_or_one_with_no_idle_content_draws_nothing() -> None:
    night = at(slot=Slot.NIGHT, hours=6)
    assert vignette(night, world()) is None
    assert apply(night, Wait(1), world()).draws == ()
    assert vignette(at(), world(None)) is None
    assert apply(at(), Wait(1), world(None)).draws == ()


def test_the_wait_is_offered_only_in_an_open_front_slot_with_nobody_at_the_counter() -> None:
    assert idles(at(), world())
    assert idles(at(slot=Slot.AFTERNOON), world())
    assert not idles(at(slot=Slot.NIGHT), world())
    assert not idles(at(hours=IDLE_HOURS - 1), world())
    assert not idles(at(), world(None))
    with_visitor = world(beats=("visitor",))
    assert counter(at(), with_visitor) == "visitor" and not idles(at(), with_visitor)


def test_the_wait_says_before_it_is_sat_when_it_spends_the_slot_s_last_hour() -> None:
    assert idles(at(hours=IDLE_HOURS + 1), world()) == Sit(IDLE_HOURS, ends_slot=False)
    last = idles(at(hours=IDLE_HOURS), world())
    assert last == Sit(IDLE_HOURS, ends_slot=True)


def test_the_last_hour_sit_ends_the_slot_as_ending_it_does_and_its_preview_says_so() -> None:
    w = world()
    last = at(hours=IDLE_HOURS)
    shown = sit_end(last, w, IDLE_HOURS)
    sat = apply(last, Wait(IDLE_HOURS), w)
    ended = apply(replace(last, hours_left=0), EndSlot(), w)
    assert shown is not None and shown == preview_end_slot(replace(last, hours_left=0), w)
    assert (sat.slot, sat.day) == (shown.next_slot, shown.arrives.day) == (ended.slot, ended.day)
    assert sat.hours_left == ended.hours_left > 0
    assert replace(sat, draws=(), turn=0) == replace(ended, turn=0)
    assert dict(sat.draws)["idle.off"] == 1, "the vignette it drew is counted before the slot ends"


def test_a_sit_that_leaves_hours_or_is_no_front_room_wait_has_no_slot_to_end() -> None:
    assert sit_end(at(hours=IDLE_HOURS + 1), world(), IDLE_HOURS) is None
    assert apply(at(hours=IDLE_HOURS + 1), Wait(IDLE_HOURS), world()).hours_left == 1
    with_visitor = world(beats=("visitor",))
    assert sit_end(at(hours=IDLE_HOURS), with_visitor, IDLE_HOURS) is None
    assert apply(at(hours=IDLE_HOURS), Wait(IDLE_HOURS), with_visitor).hours_left == 0, "a wait over a visitor is no sit"
    assert sit_end(at(hours=IDLE_HOURS), world(None), IDLE_HOURS) is None
    assert sit_end(at(slot=Slot.NIGHT, hours=IDLE_HOURS), world(), IDLE_HOURS) is None
    assert apply(at(slot=Slot.NIGHT, hours=IDLE_HOURS), Wait(IDLE_HOURS), world()).hours_left == 0
    with pytest.raises(Refused, match="not_enough_hours"):
        sit_end(at(hours=IDLE_HOURS), world(), IDLE_HOURS + 1)


def test_the_format_reads_defaults_and_refuses_what_it_cannot_honour() -> None:
    idle = idle_from_data({"off_one_in": 5, "source": "draft", "vignettes": [
        {"id": "a", "line": "la", "place": "window", "source": "draft"}, {"id": "b", "line": "lb", "place": "window", "off": True, "season": "cold", "source": "draft"}]})
    assert idle == Idle(5, (Vignette("a", "la", "window", False, None, "draft"), Vignette("b", "lb", "window", True, "cold", "draft")), "draft")
    one = {"id": "a", "line": "la", "place": "window", "source": "draft"}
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


def test_the_checks_name_unknown_ids_and_every_season_left_without_a_kind() -> None:
    idle =Idle(4, (Vignette("x", "nope", "window", False, "spring", "draft"), Vignette("o", "nope", "window", True, None, "draft")), "draft")
    found = Counter((p.where, p.reason) for p in check_content(replace(NO_CONTENT, idle=idle), _calendar(), {}))
    assert found[("idle.vignettes[0].line", "unknown_id")] == 1
    assert found[("idle.vignettes[0].season", "unknown_id")] == 1
    assert found[("idle.plain.cold", "empty_pool")] == 1 and found[("idle.plain.warm", "empty_pool")] == 1
    assert not any(where.startswith("idle.off.") for where, _ in found)
