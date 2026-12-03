"""A recapture of unchanged code writes the same bytes (app/client/test/counter/fixtures/capture.py pins each save's seed),
and those bytes are the committed fixtures.

    cd app && GOTOBEDS_TEST_PG=postgresql://postgres@127.0.0.1/postgres python ../tools/check_capture.py

Starts the API over a scratch database, runs the counter capture twice into empty directories and compares every file
with its `save_id` (the one field that differs on every capture) set to 0. Then the first capture is compared with the
files committed under app/client/test, so a content or contract change that moves an answer fails here until the
fixtures are recaptured (run capture.py as the CI job does, into app/client/test). The control runs it a third time from
a copy of the script with another seed and requires a fixture to move, so a capture that ignored its seed cannot pass.
A script, not a test: three captures take about half a minute, over the per-test ceiling."""

import os
import re
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

import psycopg
from psycopg import sql

ROOT = Path(__file__).resolve().parents[1]
CAPTURE = ROOT / "app" / "client" / "test" / "counter" / "fixtures" / "capture.py"
SAVE_ID = re.compile(r'"save_id": \d+')
COMMITTED = ROOT / "app" / "client" / "test"
SEED_LINE = re.compile(r"^SEED = (\d+)", re.M)
MIN_FIXTURES = 50


def drop_database(admin: str, name: str) -> None:
    with psycopg.connect(admin, autocommit=True) as conn:
        conn.execute(sql.SQL("DROP DATABASE IF EXISTS {} WITH (FORCE)").format(sql.Identifier(name)))


def scratch_database(admin: str, name: str) -> str:
    drop_database(admin, name)
    with psycopg.connect(admin, autocommit=True) as conn:
        conn.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(name)))
    return admin.rsplit("/", 1)[0] + "/" + name


def start_api(database: str) -> tuple[subprocess.Popen[bytes], str]:
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]
    env = {**os.environ, "DATABASE_URL": database, "BUILD_VERSION": "capture-check"}
    subprocess.run([sys.executable, "-m", "gotobeds_app.db", "migrate"], cwd=ROOT / "app", env=env, check=True, capture_output=True)
    server = subprocess.Popen([sys.executable, "-m", "uvicorn", "gotobeds_app.api.app:create_app", "--factory", "--port", str(port)],
                              cwd=ROOT / "app", env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    edge = f"http://127.0.0.1:{port}"
    for _ in range(60):
        try:
            urllib.request.urlopen(edge + "/healthz")
            return server, edge
        except OSError:
            time.sleep(0.5)
    server.terminate()
    raise SystemExit("the API did not come up")


def capture(script: Path, edge: str, database: str) -> dict[str, str]:
    """Every fixture a run of `script` writes, by path, with the save id normalised."""
    with tempfile.TemporaryDirectory() as out:
        subprocess.run([sys.executable, str(script), edge, out, database], check=True, capture_output=True)
        found = {str(p.relative_to(out)): SAVE_ID.sub('"save_id": 0', p.read_text()) for p in Path(out).rglob("*.json")}
    assert len(found) >= MIN_FIXTURES, f"only {len(found)} fixtures captured"
    return found


def moved(a: dict[str, str], b: dict[str, str]) -> list[str]:
    return sorted(k for k in a.keys() | b.keys() if a.get(k) != b.get(k))


def stale(fresh: dict[str, str]) -> list[str]:
    """The captured files whose committed copy is missing or differs, save_id normalised."""
    return sorted(k for k, text in fresh.items()
                  if not (COMMITTED / k).exists() or SAVE_ID.sub('"save_id": 0', (COMMITTED / k).read_text()) != text)


def main() -> int:
    admin = os.environ["GOTOBEDS_TEST_PG"]
    name = f"gb_capture_check_{os.getpid()}"
    database = scratch_database(admin, name)
    server = None
    try:
        server, edge = start_api(database)
        with tempfile.TemporaryDirectory() as other:
            first, second = capture(CAPTURE, edge, database), capture(CAPTURE, edge, database)
            source = CAPTURE.read_text()
            found = SEED_LINE.search(source)
            assert found, "capture.py names no SEED"
            seed = int(found.group(1))
            changed = Path(other) / "capture.py"
            changed.write_text(SEED_LINE.sub(f"SEED = {seed + 1}", source, count=1))
            control = capture(changed, edge, database)
    finally:
        if server is not None:
            server.terminate()
            server.wait()
        drop_database(admin, name)
    drift = moved(first, second)
    if drift:
        print(f"two captures of one tree differ in {len(drift)} fixtures: {drift[:5]}")
        return 1
    behind = stale(first)
    if behind:
        print(f"the committed fixtures differ from a fresh capture in {len(behind)} of {len(first)} files: {behind[:5]}; recapture them")
        return 1
    if not moved(first, control):
        print("the control (another SEED) moved no fixture, so the capture does not use its seed")
        return 1
    print(f"capture check ok: {len(first)} fixtures identical across two captures and the committed files; the control moved {len(moved(first, control))}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
