"""The trace reader on one captured harness session (`fixtures/session.json`, from `capture.py`): the save's committed
commands and the page events the api logged for it, merged into one timeline in time order, and Loki's own answer to the
reader's query giving the same events as the log."""

import json
import re
import typing
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from gotobeds_app.db.saves import TimedCommand
from gotobeds_app.trace.__main__ import follow, settings
from gotobeds_app.trace import loki
from gotobeds_app.trace.loki import PageLine, lines_of, parse, query_for
from gotobeds_app.trace.timeline import line, merge

SESSION: dict[str, typing.Any] = json.loads((Path(__file__).parent / "fixtures" / "session.json").read_text())
COMMANDS = [TimedCommand(c["position"], c["kind"], {}, datetime.fromisoformat(c["committed_at"])) for c in SESSION["commands"]]
EVENTS = sorted((p for p in map(parse, SESSION["log"]) if p is not None), key=lambda p: p.at)


def test_the_fixture_holds_a_session():
    assert len(COMMANDS) >= 2 and len(EVENTS) == len(SESSION["log"]) >= 10
    assert {"minigame_open", "step_add", "minigame_close", "dwell", "leave"} <= {p.fields["kind"] for p in EVENTS}


def test_every_command_and_event_appears_once_in_time_order():
    timeline = merge(COMMANDS, EVENTS)
    assert len(timeline) == len(COMMANDS) + len(EVENTS)
    times = [e.at for e in timeline]
    assert all(a is not None and b is not None and a <= b for a, b in zip(times, times[1:]))
    assert [e.text for e in timeline if e.source == "command"] == [f"#{c.position} {c.kind}" for c in COMMANDS]


def test_the_serve_falls_between_the_last_pencilled_step_and_the_minigame_closing():
    texts = [e.text for e in merge(COMMANDS, EVENTS)]
    serve = next(i for i, t in enumerate(texts) if t.endswith(" serve"))
    last_step = max(i for i, t in enumerate(texts) if t.startswith("step_add "))
    closed = next(i for i, t in enumerate(texts) if t.startswith("minigame_close "))
    opened = next(i for i, t in enumerate(texts) if t.startswith("minigame_open "))
    assert opened < last_step < serve < closed


def test_lokis_answer_gives_the_events_the_api_logged():
    from_loki = [p for _, raw in lines_of(SESSION["loki"]) if (p := parse(raw)) is not None]
    assert sorted(p.raw for p in from_loki) == sorted(SESSION["log"])


def test_the_query_selects_only_this_saves_events():
    save = SESSION["save"]
    filters = re.findall(r'\|= "([^"]+)" \|~ "([^"]+)"', query_for(save))
    [(contains, pattern)] = filters
    logged: list[str] = SESSION["log"]
    assert all(contains in raw and re.search(pattern, raw) is not None for raw in logged)
    other = SESSION["log"][0].replace(f" save={save} ", f" save={save}0 ")
    assert other != SESSION["log"][0] and re.search(pattern, other) is None


def test_a_line_names_its_time_source_and_fields_but_not_the_save():
    first = next(e for e in merge(COMMANDS, EVENTS) if e.source == "page" and "since=" in e.text)
    out = line(first)
    assert re.match(r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\.\d{3}Z  page     \w+ ", out), out
    assert " save=" not in out


def test_a_command_older_than_commit_times_comes_first_marked_unknown():
    old = replace(COMMANDS[0], committed_at=None)
    timeline = merge([old, *COMMANDS[1:]], EVENTS)
    assert timeline[0].at is None and line(timeline[0]).startswith("time unknown")


def test_settings_say_what_is_missing():
    assert "DATABASE_URL is not set" in str(settings({"GOTOBEDS_LOKI_URL": "http://loki"}))
    assert "GOTOBEDS_LOKI_URL is not set" in str(settings({"DATABASE_URL": "postgresql://db"}))
    assert settings({"DATABASE_URL": "postgresql://db", "GOTOBEDS_LOKI_URL": "http://a:3100, http://b:3100"}) == (
        "postgresql://db", ["http://a:3100", "http://b:3100"])


def test_follow_prints_the_whole_timeline_then_only_what_is_new(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr("gotobeds_app.trace.__main__.POLL_S", 0.0)
    half = len(EVENTS) // 2
    polls = iter([(COMMANDS[:1], EVENTS[:half]), (COMMANDS, EVENTS)])
    current: list[tuple[list[TimedCommand], list[PageLine]]] = []

    def read() -> tuple[datetime, list[TimedCommand]]:
        current[:] = [next(polls)]
        return EVENTS[0].at, current[0][0]

    printed: list[str] = []
    follow(read, lambda _start: current[0][1], printed.append, polls=2)
    assert printed == [line(e) for e in merge(COMMANDS[:1], EVENTS[:half])] + [line(e) for e in merge(COMMANDS[1:], EVENTS[half:])]


def serve(monkeypatch: pytest.MonkeyPatch, lines: list[tuple[int, str]], limit: int) -> None:
    """Loki's query_range over `lines`: start inclusive, end exclusive, forward, at most `limit` lines a page."""
    def get(base: str, params: dict[str, str]) -> object:
        lo, hi = int(params["start"]), int(params["end"])
        page = [(str(ns), raw) for ns, raw in lines if lo <= ns < hi][:int(params["limit"])]
        return {"data": {"result": [{"values": page}]}}
    monkeypatch.setattr(loki, "_get", get)
    monkeypatch.setattr(loki, "LIMIT", limit)


def fetch_all(lines: list[tuple[int, str]]) -> list[PageLine]:
    at = [datetime.fromtimestamp(ns / 1e9, timezone.utc) for ns, _ in lines]
    return loki.fetch(["http://loki"], SESSION["save"], at[0] - timedelta(seconds=1), at[-1] + timedelta(seconds=1))


def test_a_full_page_ending_inside_a_tie_loses_no_line(monkeypatch: pytest.MonkeyPatch):
    lines = lines_of(SESSION["loki"])
    tied = next(i for i, (a, b) in enumerate(zip(lines, lines[1:])) if a[0] == b[0])
    serve(monkeypatch, lines, tied + 1)
    assert sorted(p.raw for p in fetch_all(lines)) == sorted(raw for _, raw in lines)


def test_a_full_page_all_at_one_time_moves_on_and_says_so(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]):
    ns = lines_of(SESSION["loki"])[0][0]
    lines = sorted((ns, raw) for _, raw in lines_of(SESSION["loki"]))
    serve(monkeypatch, lines, 5)
    assert len(fetch_all(lines)) == 5
    assert f"5 lines share one time ({ns} ns)" in capsys.readouterr().err
