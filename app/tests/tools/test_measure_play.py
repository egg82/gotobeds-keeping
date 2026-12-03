"""tools/measure_play.py on `fixtures/save_command_lines.txt`: the api's `save.command` lines as the near site's Loki held
them from 2026-12-02 to 2026-12-03, reduced to the time, save, position, kind and `seconds_since` (all before the lines
named a `beat`; fetched with `gotobeds_app.trace.loki.raw_lines` and the query in `measure_play.QUERY`). The table is
the one `gotobeds_app/sim/story/measured.py` holds."""
from datetime import UTC, datetime
from pathlib import Path

import measure_play as mp
import pytest
from play_minutes import AWAY_SECONDS

from gotobeds_app import engine

LINES = (Path(__file__).parent / "fixtures" / "save_command_lines.txt").read_text().splitlines()
SERVE = mp.Gap("serve", mp.NO_BEAT, 10.0)


def gaps(lines: list[str]) -> list[mp.Gap]:
    return [g for g in map(mp.gap_of, lines) if g is not None]


def test_the_captured_lines_give_the_table_measured_py_holds() -> None:
    m = mp.measure(gaps(LINES))
    got = {key: mp.stat(s) for key, s in m.kept.items()}
    assert got[("serve", "-")] == mp.Stat(0.77, 0.65, 1.12, 24)
    assert got[("end_slot", "-")] == mp.Stat(0.11, 0.06, 0.20, 18)
    assert got[("introduce", "-")] == mp.Stat(0.26, 0.22, 0.32, 15)
    assert got[("make", "-")] == mp.Stat(0.51, 0.06, 0.74, 8)
    assert got[("wait", "-")] == mp.Stat(0.24, 0.22, 2.76, 6)
    assert got[("trade", "-")] == mp.Stat(0.42, 0.32, 0.89, 5)
    assert got[("next", "-")].n == 21
    assert (m.dropped, m.unmeasured, sum(len(v) for v in m.kept.values())) == (1, 5, 101)
    assert m.away == pytest.approx(44444.61)


def test_a_gap_over_the_away_limit_is_dropped_and_one_at_the_limit_is_kept() -> None:
    m = mp.measure([mp.Gap("serve", "-", AWAY_SECONDS + 1), mp.Gap("serve", "-", AWAY_SECONDS - 1),
                    mp.Gap("serve", "-", AWAY_SECONDS)])
    assert m.kept == {("serve", "-"): [AWAY_SECONDS - 1, AWAY_SECONDS]}
    assert (m.dropped, m.away, m.unmeasured) == (1, AWAY_SECONDS + 1, 0)


def test_a_command_with_no_earlier_time_is_unmeasured_not_zero() -> None:
    m = mp.measure(gaps(["ts=2026-12-02T06:00:00.000Z event=save.command save=1 position=0 kind=name"]))
    assert (m.kept, m.unmeasured) == ({}, 1)


def test_a_line_with_a_beat_groups_by_kind_and_beat_and_one_without_maps_its_kind_alone() -> None:
    head = "ts=2026-12-02T06:00:00.000Z level=info logger=gotobeds.saves event=save.command save=1 position=4"
    assert mp.gap_of(f"{head} kind=next beat=scene seconds_since=12.5") == mp.Gap("next", "scene", 12.5)
    assert mp.gap_of(f"{head} kind=thread seconds_since=3") == mp.Gap("keeping", "-", 3.0)
    assert mp.gap_of(f"{head} kind=next seconds_since=3") == mp.Gap("next", "-", 3.0)
    assert mp.gap_of("ts=2026-12-02T06:00:00.000Z event=save.appended save=1 added=2") is None


def test_every_old_wire_kind_maps_to_a_kind_the_readout_prices() -> None:
    assert set(mp.OLD_WIRE_KINDS.values()) <= set(engine.BEAT_KINDS.values())


def test_a_run_logs_its_counts_and_reads_only_the_query_it_names(monkeypatch: pytest.MonkeyPatch,
                                                                 caplog: pytest.LogCaptureFixture) -> None:
    asked: list[tuple[list[str], str]] = []

    def fake(bases: list[str], query: str, start: datetime, end: datetime) -> list[str]:
        asked.append((bases, query))
        return LINES

    monkeypatch.setattr(mp, "raw_lines", fake)
    m = mp.run("http://loki", datetime(2026, 11, 30, tzinfo=UTC), datetime(2026, 12, 4, tzinfo=UTC))
    assert asked == [(["http://loki"], mp.QUERY)] and "event=save.command" in mp.QUERY
    assert m.dropped == 1
    caplog.set_level("INFO", logger=mp.log.name)
    mp.run("http://loki", datetime(2026, 11, 30, tzinfo=UTC), datetime(2026, 12, 4, tzinfo=UTC))
    fields = {r.getMessage(): dict(getattr(r, "fields", {})) for r in caplog.records}
    assert fields["measure_play.done"] == {"lines": 107, "commands": 107, "kinds": 10, "dropped": 1, "unmeasured": 5}
    assert fields["measure_play.start"]["end"] == datetime(2026, 12, 4, tzinfo=UTC).date()
