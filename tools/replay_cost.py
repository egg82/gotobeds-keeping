"""How long one HTTP command takes against a save whose log is late-game length (docs/engineering/saves.md, "Replay cost").

Each simulator run's log is stored in the database as a real save is, through `PgSaves.append`, cut at the first
command played on each target day; the command played there next (a Next, a make, a night working) is then sent to the
running API as the page sends it, and the save is cut back to the same length before the next sample. A GET of the state
is timed too: it is the replay and the view without the write. Each case is timed twice: with no checkpoint, so the
whole log replays (a read that cannot use the checkpoint), and with the checkpoint at the cut that playing over HTTP
would have left (every other command).

    cd app && PYTHONPATH=. python ../tools/replay_cost.py --api http://127.0.0.1:8991 \\
        --database postgresql+psycopg://postgres@127.0.0.1:55440/gb_replay

The API must run against that database, from the same checkout, constrained as the pod is (see the doc). A tool, not a
test: it prints a table and asserts only that the API wrote its checkpoints under the rules this checkout names."""

import argparse
import http.client
import json
import statistics
import time
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from urllib.parse import urlsplit

from sqlalchemy import Engine, create_engine, delete, insert, select, update

from gotobeds_app import engine
from gotobeds_app.db.tables import save_checkpoints, save_commands, save_snapshots, saves
from gotobeds_app.saves.interface import Command
from gotobeds_app.saves.rules import rules_digest
from gotobeds_app.saves.service import PgSaves
from gotobeds_app.services import shipped
from gotobeds_app.sim.run import play

DAYS = (30, 150, 284, 417)
KINDS: dict[str, tuple[str, ...]] = {"next": ("next",), "make": ("make",),
                                     "working": ("thread", "unthread", "call_back", "burn", "renew")}
RUNS = ((1, "diligent"), (2, "obliging"), (3, "random"), (1, "random"))
"""Seeds 1 to 3 as the pull request's simulator runs them, and the longest log of seeds 1 to 40 by every player to day
284: the random player's at seed 1."""


@dataclass(frozen=True)
class Log:
    seed: int
    player: str
    commands: tuple[engine.Command, ...]
    days: tuple[int, ...]
    """The day each command was played on."""


@dataclass(frozen=True)
class Case:
    log: Log
    target: int
    kind: str
    at: int
    """The command sent: the log is stored cut to its first `at` commands."""


class Api:
    def __init__(self, url: str) -> None:
        parts = urlsplit(url)
        self._conn = http.client.HTTPConnection(parts.hostname or "127.0.0.1", parts.port or 80)
        self._origin = f"https://{parts.netloc}"
        """As the page's browser sends it: the API refuses a write whose origin is not its own host over https."""
        self._cookie = ""

    def call(self, method: str, path: str, body: object = None) -> tuple[int, dict[str, object], float]:
        """Status, JSON body and wall seconds from sending the request to reading the whole reply."""
        headers = {"Content-Type": "application/json", "Cookie": self._cookie, "Origin": self._origin}
        data = None if body is None else json.dumps(body)
        start = time.perf_counter()
        self._conn.request(method, path, body=data, headers=headers)
        reply = self._conn.getresponse()
        raw = reply.read()
        spent = time.perf_counter() - start
        cookie = reply.getheader("set-cookie")
        if cookie:
            self._cookie = cookie.split(";", 1)[0]
        return reply.status, (json.loads(raw) if raw else {}), spent


def simulated(days: int) -> list[Log]:
    library = shipped()
    world = library.world()
    found: list[Log] = []
    for seed, player in RUNS:
        run = play(library, seed, player, days)
        played: list[int] = []
        state = engine.new_game(seed, world)
        for command in run.log:
            played.append(state.day)
            state = engine.apply(state, command, world)
        found.append(Log(seed, player, run.log, tuple(played)))
    return found


def cases(log: Log) -> list[Case]:
    """For each day and kind, the first command of that kind played on or after the day; the last one before it when
    the log has none after (a player who never makes again), and nothing when it has none at all."""
    found: list[Case] = []
    for target in DAYS:
        start = next((i for i, d in enumerate(log.days) if d >= target), len(log.commands))
        for kind, wire in KINDS.items():
            hits = [i for i, c in enumerate(log.commands) if engine.to_wire(c)[0] in wire]
            later = [i for i in hits if i >= start]
            at = later[0] if later else (hits[-1] if hits else None)
            if at is not None:
                found.append(Case(log, target, kind, at))
    return found


def store(api: Api, db: Engine, case: Case) -> int:
    """A new save holding the case's log cut to `at`, written as the API writes a log; its id."""
    status, made, _ = api.call("POST", "/api/saves")
    assert status == 201, (status, made)
    save_id = int(str(made["save_id"]))
    with db.begin() as conn:
        account = conn.execute(update(saves).where(saves.c.id == save_id).values(seed=case.log.seed)
                               .returning(saves.c.account_id)).scalar_one()
    wire = [Command(*engine.to_wire(c)) for c in case.log.commands[:case.at]]
    if wire:
        PgSaves(db, lambda: datetime.now(UTC), 0, format=engine.FORMAT).append(account, save_id, 0, wire)
    return save_id


def cut_back(db: Engine, save_id: int, at: int, snapshot: dict[str, object] | None) -> None:
    """The save's log back to `at` commands, with `snapshot` as its checkpoint there, or none, and no snapshot."""
    with db.begin() as conn:
        conn.execute(delete(save_commands).where(save_commands.c.save_id == save_id, save_commands.c.position >= at))
        conn.execute(update(saves).where(saves.c.id == save_id).values(commands=at))
        conn.execute(delete(save_snapshots).where(save_snapshots.c.save_id == save_id))
        conn.execute(delete(save_checkpoints).where(save_checkpoints.c.save_id == save_id))
        if snapshot is not None:
            conn.execute(insert(save_checkpoints).values(save_id=save_id, position=at, format=engine.FORMAT,
                                                         rules=rules_digest(), release=0, state=snapshot))


def check_rules(db: Engine, save_id: int) -> None:
    with db.connect() as conn:
        rules = conn.execute(select(save_checkpoints.c.rules).where(save_checkpoints.c.save_id == save_id)).scalar_one()
    assert rules == rules_digest(), "the API runs other rules than this checkout: the timings would not be this checkout's"


def measure(api: Api, db: Engine, world: engine.World, case: Case, samples: int,
            snapshot: bool) -> tuple[list[float], list[float]]:
    """Seconds per POST of the case's command and per GET of the state, `samples` each after one warm-up of each."""
    save_id = store(api, db, case)
    start = engine.state_to_wire(engine.replay(case.log.seed, case.log.commands[:case.at], world)) if snapshot else None
    cut_back(db, save_id, case.at, start)
    kind, payload = engine.to_wire(case.log.commands[case.at])
    posts: list[float] = []
    gets: list[float] = []
    for i in range(samples + 1):
        status, body, spent = api.call("POST", f"/api/saves/{save_id}/commands",
                                       {"after": case.at, "kind": kind, "payload": payload})
        assert status == 200, (status, body)
        if not i:
            check_rules(db, save_id)
        cut_back(db, save_id, case.at, start)
        status, body, got = api.call("GET", f"/api/saves/{save_id}/state")
        assert status == 200, (status, body)
        cut_back(db, save_id, case.at, start)
        if i:
            posts.append(spent)
            gets.append(got)
    api.call("DELETE", f"/api/saves/{save_id}")
    return posts, gets


def ms(values: Sequence[float], q: int) -> str:
    return f"{statistics.quantiles(values, n=100, method='inclusive')[q - 1] * 1000:.0f}"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--api", required=True)
    parser.add_argument("--database", required=True, help="SQLAlchemy URL of the database the API uses")
    parser.add_argument("--samples", type=int, default=30)
    parser.add_argument("--days", type=int, default=418, help="the day the simulator plays to")
    args = parser.parse_args()
    api, db = Api(args.api), create_engine(args.database)
    print("ms; whole = no snapshot, the log replayed from its start; snap = from the snapshot at log_at")
    print("seed player   day kind     log_at played_day  whole: post_p50 post_p95 get_p50  snap: post_p50 post_p95 get_p50")
    world = shipped().world()
    for log in simulated(args.days):
        print(f"# seed {log.seed} {log.player}: {len(log.commands)} commands, last played on day {log.days[-1]}")
        for case in cases(log):
            whole, whole_gets = measure(api, db, world, case, args.samples, snapshot=False)
            snap, snap_gets = measure(api, db, world, case, args.samples, snapshot=True)
            print(f"{log.seed:<4} {log.player:<9} {case.target:<4} {case.kind:<8} {case.at:<6} {log.days[case.at]:<11} "
                  f"{ms(whole, 50):>14} {ms(whole, 95):>8} {ms(whole_gets, 50):>7} "
                  f"{ms(snap, 50):>14} {ms(snap, 95):>8} {ms(snap_gets, 50):>7}")


if __name__ == "__main__":
    main()
