"""tools/play_minutes.py on a save the running API stored (`fixtures/minutes_save.json`, from `capture_minutes.py`):
every command given a beat kind, every second between the first and last command either charged to a kind or dropped
as time away, and a row older than the times left unmeasured rather than read as zero."""
import json
from collections import Counter
from dataclasses import replace
from datetime import datetime
from pathlib import Path

import psycopg
import pytest
from psycopg.types.json import Jsonb

import play_minutes as pm
from gotobeds_app.db.saves import TimedCommand
from gotobeds_app.services import shipped
from tests.db.impl_fixture import impl_template, impl_url

__all__ = ["impl_template", "impl_url"]

FIXTURE = json.loads((Path(__file__).parent / "fixtures" / "minutes_save.json").read_text())
SEED: int = FIXTURE["seed"]
LOG = [TimedCommand(c["position"], c["kind"], c["payload"], datetime.fromisoformat(c["committed_at"]))
       for c in FIXTURE["commands"]]
KINDS = pm.beat_kinds(SEED, LOG, shipped().world())
STAMPS = [c.committed_at for c in LOG]


def _span(stamps: list[datetime | None]) -> float:
    first, last = stamps[0], stamps[-1]
    assert first is not None and last is not None
    return (last - first).total_seconds()


def _kept(times: pm.SaveTimes) -> float:
    return sum(sum(gaps) for gaps in times.seconds.values())


def test_every_command_gets_a_beat_kind_and_each_next_is_a_scene_or_a_visit_let_go():
    assert all(c.committed_at is not None for c in LOG)  # control: the API stamped every row it wrote
    wire, kinds = Counter(c.kind for c in LOG), Counter(KINDS)
    assert kinds["scene"] + kinds["let_go"] == wire["next"] and kinds["scene"] and kinds["let_go"]
    assert "next_unreplayed" not in kinds
    assert {"serve", "make", "hand_over", "wait", "keeping", "releasing", "calling_back", "forgetting"} <= set(kinds)
    assert [kinds[k] for k in ("keeping", "releasing", "calling_back", "forgetting")] == [
        wire[k] for k in ("thread", "unthread", "call_back", "burn")]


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
    one = pm.measure(1, KINDS, STAMPS)
    rows = {r.kind: r for r in pm.suggest([one, replace(one, save_id=2)])}
    serve = one.seconds["serve"]
    assert rows["serve"].commands == 2 * len(serve)
    assert rows["serve"].minutes == round(sum(serve) / len(serve) / 60, 2)
    assert rows["serve"].current == ("MINUTES_DIAGNOSIS", 6.0) and rows["keeping"].current == ("MINUTES_KEEPING", 6.0)
    assert rows["make"].current is None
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
