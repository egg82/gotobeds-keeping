"""tools/play_minutes.py on saves the running API stored (`fixtures/minutes_save.json`, from `capture_minutes.py`):
every command given the kind the readout prices it as, every second between a save's first and last command either
charged to a kind or dropped as time away, and a row older than the times left unmeasured rather than read as zero."""
import json
import typing
from collections import Counter
from dataclasses import replace
from datetime import datetime
from pathlib import Path

import psycopg
import pytest
from psycopg.types.json import Jsonb

import play_minutes as pm
from gotobeds_app import engine
from gotobeds_app.db.saves import TimedCommand
from gotobeds_app.services import shipped
from gotobeds_app.sim import readout
from tests.db.impl_fixture import impl_template, impl_url

__all__ = ["impl_template", "impl_url"]

WORLD = shipped().world()
FIXTURE: list[dict[str, typing.Any]] = json.loads((Path(__file__).parent / "fixtures" / "minutes_save.json").read_text())["saves"]
SAVES = [(f["seed"], [TimedCommand(c["position"], c["kind"], c["payload"], datetime.fromisoformat(c["committed_at"]))
                      for c in f["commands"]]) for f in FIXTURE]
SEED, LOG = SAVES[0]
KINDS = pm.beat_kinds(SEED, LOG, WORLD)
STAMPS = [c.committed_at for c in LOG]


def _span(stamps: list[datetime | None]) -> float:
    first, last = stamps[0], stamps[-1]
    assert first is not None and last is not None
    return (last - first).total_seconds()


def _kept(times: pm.SaveTimes) -> float:
    return sum(sum(gaps) for gaps in times.seconds.values())


def _all() -> list[pm.SaveTimes]:
    return [pm.measure(i, pm.beat_kinds(seed, log, WORLD), [c.committed_at for c in log])
            for i, (seed, log) in enumerate(SAVES)]


def test_every_command_gets_the_kind_the_readout_prices_and_each_next_is_a_scene_a_visit_let_go_or_closed_terms():
    assert all(c.committed_at is not None for _, log in SAVES for c in log)  # control: the API stamped every row
    wire = Counter(c.kind for _, log in SAVES for c in log)
    kinds = Counter(k for seed, log in SAVES for k in pm.beat_kinds(seed, log, WORLD))
    assert pm.UNREPLAYED not in kinds
    assert kinds["scene"] + kinds["let_go"] + kinds["closes_terms"] == wire["next"]
    assert set(readout.MINUTES) - set(kinds) == {"stay_up", "find_clue", "name"}  # the simulator never sends these
    assert [kinds[k] for k in ("keeping", "releasing", "calling_back", "forgetting")] == [
        wire[k] for k in ("thread", "unthread", "call_back", "burn")]


def test_the_readout_has_a_price_named_for_every_kind_and_a_kind_for_every_command():
    assert all(getattr(readout, f"MINUTES_{k.upper()}") == v for k, v in readout.MINUTES.items())
    commands = set(typing.get_args(engine.Command.__value__))
    assert commands - set(readout.KINDS) == {engine.Next} and set(readout.KINDS.values()) < set(readout.MINUTES)


def test_every_second_is_charged_to_a_kind_or_dropped_and_the_first_command_is_unmeasured():
    whole = pm.measure(1, KINDS, STAMPS)
    assert (whole.commands, whole.unmeasured, whole.dropped, whole.away) == (len(LOG), 1, 0, 0.0)
    assert _kept(whole) == pytest.approx(_span(STAMPS))
    gaps = [(b - a).total_seconds() for a, b in zip(STAMPS, STAMPS[1:]) if a is not None and b is not None]
    limit = sorted(gaps)[len(gaps) // 2]
    cut = pm.measure(1, KINDS, STAMPS, away=limit)
    assert cut.dropped == sum(g > limit for g in gaps) > 0
    assert cut.away == pytest.approx(sum(g for g in gaps if g > limit))
    assert _kept(cut) + cut.away == pytest.approx(_span(STAMPS))


def test_rows_older_than_the_times_are_unmeasured_and_no_gap_spans_them():
    old = [None] * 10 + STAMPS[10:]
    times = pm.measure(1, KINDS, old)
    assert times.unmeasured == 11
    assert sum(len(g) for g in times.seconds.values()) == len(LOG) - 11
    assert _kept(times) == pytest.approx(_span(old[10:]))


def test_the_suggestion_is_each_kinds_mean_beside_the_constant_pricing_it_and_the_report_says_what_was_dropped():
    measured = _all()
    rows = {r.kind: r for r in pm.suggest(measured)}
    serve = [g for m in measured for g in m.seconds.get("serve", [])]
    assert rows["serve"].commands == len(serve)
    assert rows["serve"].minutes == round(sum(serve) / len(serve) / 60, 2)
    assert rows["serve"].current == ("MINUTES_SERVE", 6.0) and rows["make"].current == ("MINUTES_MAKE", 0.0)
    assert all(r.current is not None for r in rows.values())  # every kind the tool measured, the readout prices
    doubled = {r.kind: r.commands for r in pm.suggest([*measured, replace(measured[0], save_id=9)])}
    assert doubled["end_slot"] == rows["end_slot"].commands + len(measured[0].seconds["end_slot"])
    printed = pm.report([pm.measure(7, KINDS, STAMPS, away=1.0)], away=1.0)
    assert printed[0].startswith("AWAY_SECONDS=1:")
    assert printed[1].startswith(f"save 7: {len(LOG)} commands") and " gaps dropped as away (" in printed[1]


def test_the_tool_reads_a_stored_save_with_its_times_from_the_database(impl_url: str):
    with psycopg.connect(impl_url, autocommit=True) as conn:
        account = conn.execute("INSERT INTO accounts (created_at) VALUES (now()) RETURNING id").fetchone()
        assert account is not None
        save = conn.execute("INSERT INTO saves (account_id, seed, created_at, updated_at, commands, release, number) "
                            "VALUES (%s, %s, now(), now(), %s, 1, 1) RETURNING id", (account[0], SEED, len(LOG))).fetchone()
        assert save is not None
        with conn.cursor() as cur:
            cur.executemany("INSERT INTO save_commands (save_id, position, kind, payload, committed_at) "
                            "VALUES (%s, %s, %s, %s, %s)",
                            [(save[0], c.position, c.kind, Jsonb(c.payload), c.committed_at) for c in LOG])
        conn.execute("INSERT INTO saves (account_id, seed, created_at, updated_at, commands, release, number) "
                     "VALUES (%s, 1, now(), now(), 0, 1, 2)", (account[0],))  # no timed command: not read by default
    assert pm.read(impl_url, []) == [pm.measure(save[0], KINDS, STAMPS)]
    with pytest.raises(SystemExit):
        pm.read(impl_url, [save[0] + 99])
