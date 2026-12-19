"""Fixtures for the visits contract tests: a small calendar, content built with `content_from_data`, and fake diagnosis
cases (plain objects implementing the documented `serve` protocol, so no minigame is needed).

Day 1 is Monday 2 February 2026. Events begin on known days: `tue` (days 2, 9), `wed` (3, 10), `thu` (4, 11), `fri` (5, 12).
`shut` closes the morning of day 3 and `dusk` the afternoon of day 4. `ghost` happened once, long ago (no_such_day)."""
from collections.abc import Callable, Iterable, Sequence
from dataclasses import replace
from typing import Any

from gotobeds_app.engine import (
    SLOT_HOURS,
    Calendar,
    Command,
    EndSlot,
    Misread,
    Next,
    Refused,
    Slot,
    State,
    World,
    apply,
    calendar_from_data,
    counter,
    content_from_data,
    new_game,
)

SLOTS = ("morning", "afternoon", "night")
SLOT_OF = {"morning": Slot.MORNING, "afternoon": Slot.AFTERNOON, "night": Slot.NIGHT}


def calendar_data(first_day: str = "2026-02-02") -> dict[str, Any]:
    def weekly(ident: str, weekday: str, **extra: Any) -> dict[str, Any]:
        return {"id": ident, "name": ident.title(), "when": {"weekdays": [weekday]}, **extra}

    return {
        "first_day": first_day,
        "feasts": [],
        "events": [
            weekly("tue", "tuesday"),
            weekly("wed", "wednesday"),
            weekly("thu", "thursday"),
            weekly("fri", "friday"),
            {"id": "shut", "name": "Shut", "when": {"dates": ["2026-02-04"]}, "closes": ["morning"]},
            {"id": "dusk", "name": "Dusk", "when": {"dates": ["2026-02-05"]}, "closes": ["afternoon"]},
            {"id": "ghost", "name": "Ghost", "when": {"dates": ["2020-01-01"]}},
        ],
        "moon": {"source": "test", "phases": []},
    }


def calendar(first_day: str = "2026-02-02") -> Calendar:
    return calendar_from_data(calendar_data(first_day))


def _line(ident: str) -> dict[str, Any]:
    return {"id": ident, "speaker": "shop", "mood": "neutral", "text": ident, "source": "draft"}


def _diagnosis(ident: str, case: str, due_in_days: int | None) -> dict[str, Any]:
    visit: dict[str, Any] = {
        "id": ident, "villager": "wilf", "kind": "diagnosis", "source": "draft", "case": case,
        "request": ["l_req"],
        "on_outcome": {"cured": {"meets": "real_problem", "line": "l_out"}},
    }
    if due_in_days is not None:
        visit["due_in_days"] = due_in_days
    return visit


def _trade(ident: str) -> dict[str, Any]:
    return {"id": ident, "villager": "wilf", "kind": "trade", "source": "draft", "opening": ["l_req"],
            "offers": ["salt"], "wants": ["tea"]}


def _scene(ident: str) -> dict[str, Any]:
    return {"id": ident, "cast": ["wilf"], "lines": ["l_req"], "source": "draft"}


# Beat ids: the diagnosis visits d_three/d_one/d_two/d_free/d_alt differ in due_in_days (3, 1, 2, none, 3) and the case.
VISITS: dict[str, Callable[[], dict[str, Any]]] = {
    "d_three": lambda: _diagnosis("d_three", "case_a", 3),
    "d_one": lambda: _diagnosis("d_one", "case_a", 1),
    "d_two": lambda: _diagnosis("d_two", "case_a", 2),
    "d_free": lambda: _diagnosis("d_free", "case_a", None),
    "d_alt": lambda: _diagnosis("d_alt", "case_b", 3),
    "t_one": lambda: _trade("t_one"),
    "t_two": lambda: _trade("t_two"),
    "s_one": lambda: _scene("s_one"),
    "s_two": lambda: _scene("s_two"),
}
DUE_IN = {"d_three": 3, "d_one": 1, "d_two": 2, "d_alt": 3}


def content_data(played: Sequence[tuple[int, dict[str, list[str]]]]) -> dict[str, Any]:
    """Content whose played days are `played`: (day, {"morning": [beat ids], ...}), ascending by day."""
    visits = [v() for k, v in VISITS.items() if k[0] in "dt"]
    scenes = [v() for k, v in VISITS.items() if k[0] == "s"]
    return {
        "villagers": [{"id": "wilf", "name": "Wilf", "role": "patron", "source": "draft"}],
        "ingredients": [{"id": "salt", "name": "Salt", "from": [{"kind": "herb_bed"}], "source": "draft"}],
        "remedies": [{"id": "tea", "name": "Tea", "on_hand": 9, "source": "draft"}],
        "recipes": [],
        "lines": [_line("l_req"), _line("l_out")],
        "visits": visits,
        "scenes": scenes,
        "days": {"played": [{"day": d, **slots, "source": "draft"} for d, slots in played], "unplaced": []},
    }


class FakeCase:
    """A case with a fixed table of (condition, remedy) -> outcome id, following the documented `serve` protocol."""

    CONDITIONS = ("c1", "c2")
    ailment: str | None = None
    REMEDIES = ("r1", "r2", "r3")

    def __init__(self, table: dict[tuple[str, str], str]) -> None:
        self.table = table
        self.calls: list[tuple[str, str]] = []

    def serve(self, condition: str, remedy: str) -> str:
        self.calls.append((condition, remedy))
        if condition not in self.CONDITIONS:
            raise Refused("unknown_condition")
        if remedy not in self.REMEDIES:
            raise Refused("unknown_remedy")
        if (condition, remedy) not in self.table:
            raise Refused("fizzled")
        return self.table[(condition, remedy)]

    def outcomes(self) -> dict[str, str]:
        return {r: o for (_, r), o in reversed(self.table.items())}

    def name(self, remedy: str) -> str | None:
        return remedy.upper() if remedy in self.REMEDIES else None

    def said(self, remedy: str) -> str | None:
        return remedy if remedy in self.REMEDIES else None

    def has_dose(self, remedy: str) -> bool:
        return True

    def treats_one(self, outcome: str) -> bool:
        return sum(o == outcome for o in self.table.values()) == 1

    def misread(self, condition: str) -> tuple[Misread, ...]:
        return ()


def calls(w: World, case: str) -> list[tuple[str, str]]:
    """The (condition, remedy) steps asked of the fake case `case` so far."""
    fake = w.cases[case]
    assert isinstance(fake, FakeCase)
    return fake.calls


def cases() -> dict[str, FakeCase]:
    """Two cases that answer the same step differently, so a wrong case lookup shows."""
    return {
        "case_a": FakeCase({("c1", "r1"): "cured_a", ("c1", "r2"): "worse_a", ("c2", "r2"): "slept_a"}),
        "case_b": FakeCase({("c1", "r1"): "cured_b", ("c1", "r2"): "worse_b"}),
    }


def world(played: Sequence[tuple[int, dict[str, list[str]]]], first_day: str = "2026-02-02") -> World:
    return World(calendar(first_day), content_from_data(content_data(played)), cases())


def day_of(*morning_afternoon_night: Iterable[str]) -> dict[str, list[str]]:
    """`day_of(["a"], [], ["b"])` is the beats of a played day, morning to night; omitted slots are empty."""
    given = [list(beats) for beats in morning_afternoon_night]
    return {name: given[i] if i < len(given) else [] for i, name in enumerate(SLOTS)}


# The standard world: day 1 is full, day 3 is played (its morning is closed), days 2 and 4+ are not.
DAY1 = day_of(["d_three", "s_one", "t_one", "d_free"], ["d_one", "d_two"], ["s_two", "t_two"])
DAY3 = day_of(["t_two", "d_alt"], ["t_one"])
STANDARD = ((1, DAY1), (3, DAY3))


def standard() -> World:
    return world(STANDARD)


def do(state: State, w: World, *commands: Command) -> State:
    for command in commands:
        state = apply(state, command, w)
    return state


def start(w: World, seed: int = 1) -> State:
    return new_game(seed, w)


def place(w: World, day: int, slot: str, seed: int = 1) -> State:
    """A new game's state put at `slot` of `day` as if play had just entered it, with nothing let go on the way. For
    tests of rules other than passing: an empty slot is never entered by play (`engine/passing/empty.py`)."""
    hours = 0 if w.calendar.is_closed(day, SLOT_OF[slot]) else SLOT_HOURS[SLOT_OF[slot]]
    return replace(new_game(seed, w), day=day, slot=SLOT_OF[slot], hours_left=hours, beat=0)


def refusal(state: State, command: Command, w: World) -> str:
    """The code `apply` refuses with; fails the test if it does not refuse."""
    try:
        apply(state, command, w)
    except Refused as refused:
        return refused.reason
    raise AssertionError(f"{command} was not refused")


def passes(state: State, w: World, n: int) -> State:
    """`n` EndSlot commands."""
    return do(state, w, *[EndSlot()] * n)


def to_slot(state: State, w: World, day: int, slot: str) -> State:
    """EndSlot until the state is at `slot` of `day`."""
    for _ in range(200):
        if state.day == day and state.slot == SLOT_OF[slot]:
            return state
        state = apply(state, EndSlot(), w)
    raise AssertionError("never reached")


def to_counter(state: State, w: World, beat: str) -> State:
    """Next until `beat` is at the counter (the beats before it go)."""
    while counter(state, w) != beat:
        state = apply(state, Next(), w)
    return state


def owing(state: State, w: World, command: Command, remedy: str) -> State:
    """`command` applied with none of `remedy` on the shelf, then the stock as it was: a serve at the counter that owes
    `remedy` leaves the visit owed it (with one on the shelf the villager would take it at once,
    `engine/counter/visits.py`)."""
    held = state.stock
    return replace(apply(replace(state, stock=tuple(x for x in held if x[0] != remedy)), command, w), stock=held)


def hours(slot: str) -> int:
    return SLOT_HOURS[SLOT_OF[slot]]
