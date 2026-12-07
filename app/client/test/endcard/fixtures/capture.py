"""Captures the API's real state once play is over, for the end card's tests and the fit check: python
client/test/endcard/fixtures/capture.py <edge> <test dir> <database url>, into <test dir>/endcard/fixtures. Needs a
running instance over that database. Plays the route on file to Nine nights in process (the API replays the whole log on
every command, so walking 400 commands over HTTP would take minutes), appends it to a new save whose seed it sets, and
writes the state the API then serves. Run again after the contract or the endings change."""
import json
import os
import sys
import urllib.request
from pathlib import Path

import psycopg

EDGE, OUT, DATABASE = sys.argv[1], sys.argv[2], sys.argv[3]
os.environ["DATABASE_URL"] = DATABASE
HOST = EDGE.split("://", 1)[1]
sys.path.insert(0, str(Path(__file__).resolve().parents[4]))

from gotobeds_app import engine  # noqa: E402 -- sys.path and DATABASE_URL are set above
from gotobeds_app.api.app import create_app  # noqa: E402 -- sys.path and DATABASE_URL are set above
from gotobeds_app.content import load_content  # noqa: E402 -- sys.path and DATABASE_URL are set above
from gotobeds_app.saves.interface import Command  # noqa: E402 -- sys.path and DATABASE_URL are set above
from gotobeds_app.sim.branches.routes import load_routes, route_player  # noqa: E402 -- sys.path and DATABASE_URL are set above
from gotobeds_app.sim.run import play  # noqa: E402 -- sys.path and DATABASE_URL are set above

SEED = 1  # the route on file reaches Nine nights' end card from this seed
library = load_content()
route = next(r for r in load_routes(library.world()) if r.to == "nine_nights" and r.name.startswith("Bryony served for the most trust, the others"))
run = play(library, SEED, "route:end-card", 430, using=route_player(route), checked=False)
assert run.state.ending is not None and engine.over(run.state, library.world()), "the route no longer reaches its end card"
cookie: str | None = None


def call(method: str, path: str) -> object:
    global cookie
    headers = {"content-type": "application/json", "origin": f"https://{HOST}"}
    if cookie:
        headers["cookie"] = cookie
    r = urllib.request.urlopen(urllib.request.Request(EDGE + path, method=method, headers=headers, data=b"{}" if method == "POST" else None))
    if r.headers.get("set-cookie"):
        cookie = r.headers["set-cookie"].split(";")[0]
    raw = r.read()
    return json.loads(raw) if raw else None


listed = call("GET", "/api/saves")
assert isinstance(listed, dict)
for old in listed["saves"]:  # an account holds only a few saves
    call("DELETE", f"/api/saves/{old['save_id']}")
made = call("POST", "/api/saves")
assert isinstance(made, dict)
save_id = made["save_id"]
with psycopg.connect(DATABASE, autocommit=True) as db:
    assert db.execute("UPDATE saves SET seed = %s WHERE id = %s AND commands = 0", (SEED, save_id)).rowcount == 1
    account = db.execute("SELECT account_id FROM saves WHERE id = %s", (save_id,)).fetchone()[0]
create_app().state.services.saves.append(account, save_id, 0, [Command(*engine.to_wire(c)) for c in run.log])
state = call("GET", f"/api/saves/{save_id}/state")
assert isinstance(state, dict) and state["end_card"] is not None
out = Path(OUT) / "endcard" / "fixtures" / "nine_nights_over.json"
out.write_text(json.dumps(state, indent=1) + "\n")
print("wrote", out.name, "commands", len(run.log))
