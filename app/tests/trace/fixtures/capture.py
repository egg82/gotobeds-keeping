"""Captures `session.json` for the trace reader's test from one live harness session: the save's committed commands as
the database holds them (position, kind, commit time; never the payload, which can carry the player's name), the
`page.event` lines the api logged for it, and Loki's own answer to the reader's query once those lines were shipped to
a Loki of the cluster's version.

    cd app && PYTHONPATH=. python tests/trace/fixtures/capture.py --database postgresql://…/harness --api-log …/api.log \\
        --loki http://127.0.0.1:3100 --save 1
"""
import argparse
import json
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

from gotobeds_app.db import saves as rows
from gotobeds_app.db.engine import connect
from gotobeds_app.trace.loki import parse, query_for

OUT = Path(__file__).with_name("session.json")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--database", required=True)
    parser.add_argument("--api-log", required=True)
    parser.add_argument("--loki", required=True)
    parser.add_argument("--save", type=int, required=True)
    args = parser.parse_args()
    db = connect(args.database)
    with db.engine.connect() as conn:
        found = rows.timed_log(conn, args.save)
    db.close()
    assert found is not None, f"no save {args.save}"
    commands = [{"position": c.position, "kind": c.kind,
                 "committed_at": None if c.committed_at is None else c.committed_at.isoformat()} for c in found[1]]
    log = [ln.rstrip("\n") for ln in open(args.api_log) if (p := parse(ln.rstrip("\n"))) is not None
           and p.fields.get("save") == str(args.save)]
    now = datetime.now(timezone.utc)
    params = {"query": query_for(args.save), "start": str(int((now - timedelta(days=1)).timestamp() * 1e9)),
              "end": str(int(now.timestamp() * 1e9)), "limit": "5000", "direction": "forward"}
    with urllib.request.urlopen(f"{args.loki}/loki/api/v1/query_range?{urllib.parse.urlencode(params)}") as answer:
        loki = json.load(answer)
    OUT.write_text(json.dumps({"save": args.save, "commands": commands, "log": log, "loki": loki}, indent=1) + "\n")
    print(f"wrote {OUT.name}: {len(commands)} commands, {len(log)} logged events")


if __name__ == "__main__":
    main()
