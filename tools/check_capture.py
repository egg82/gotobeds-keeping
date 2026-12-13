"""A recapture of unchanged code writes the same bytes (each capture.py in tools/capture_sets.py pins its saves' seed),
and those bytes are the committed fixtures.

    cd app && GOTOBEDS_TEST_PG=postgresql://postgres@127.0.0.1/postgres python ../tools/check_capture.py

`--slice FILE` runs only a pull request's slice of the sets (`slice_sets` in capture_sets.py; FILE is what tools/touched.py
writes), names the touched sets it leaves to the nightly, and leaves the check for committed fixtures no set writes to the
nightly, which runs every set.
For every capture set it runs the capture twice into empty directories, each over its own empty database (and its own
API, for a set that talks to one), and compares every file once the fields the set lets vary are normalised. Then the
first capture is compared with the files committed under app/client/test, so a content or contract change that moves
an answer fails here until the fixtures are recaptured (run each capture.py into app/client/test). The control runs it
a third time from a copy of the script with another seed: for a set whose answers read the seed a fixture must move, so
a capture that ignored its seed cannot pass; for the others none may, so a set that starts to read it is said.
Each capture starts from an empty database because the front's answers carry the rate limits' counts and the save ids.
The three captures of a set run side by side, each over its own database. A script, not a test: the captures take
about a minute, over the per-test ceiling."""

import json
import os
import re
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
import uuid
from collections.abc import Generator
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from pathlib import Path

import psycopg
from psycopg import sql

from capture_sets import SETS, TEST, CaptureSet, normalise, orphan_message, slice_sets, uncaptured

ROOT = Path(__file__).resolve().parents[1]
SEED_LINE = re.compile(r"^SEED = (\d+)", re.M)


class CaptureFailed(Exception):
    pass


def drop_database(admin: str, name: str) -> None:
    with psycopg.connect(admin, autocommit=True) as conn:
        conn.execute(sql.SQL("DROP DATABASE IF EXISTS {} WITH (FORCE)").format(sql.Identifier(name)))


def scratch_database(admin: str, name: str) -> str:
    drop_database(admin, name)
    with psycopg.connect(admin, autocommit=True) as conn:
        conn.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(name)))
    return admin.rsplit("/", 1)[0] + "/" + name


def environment(database: str) -> dict[str, str]:
    return {**os.environ, "DATABASE_URL": database, "BUILD_VERSION": "capture-check", "PYTHONPATH": str(ROOT / "app")}


def start_api(database: str) -> tuple[subprocess.Popen[bytes], str]:
    # The socket is bound here and handed to uvicorn, so no other capture's server can take the port between the choice and the start.
    with socket.socket() as bound:
        bound.bind(("127.0.0.1", 0))
        edge = f"http://127.0.0.1:{bound.getsockname()[1]}"
        server = subprocess.Popen([sys.executable, "-m", "uvicorn", "gotobeds_app.api.app:create_app", "--factory", "--fd", str(bound.fileno())],
                                  cwd=ROOT / "app", env=environment(database), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                  pass_fds=[bound.fileno()])
    for _ in range(60):
        try:
            urllib.request.urlopen(edge + "/healthz")
            return server, edge
        except OSError:
            time.sleep(0.5)
    server.terminate()
    raise SystemExit("the API did not come up")


@contextmanager
def empty_database(admin: str, serve: bool) -> Generator[tuple[str, str]]:
    """A migrated database nothing has written to, and the edge of an API over it when `serve` (else "")."""
    name = f"gb_capture_check_{os.getpid()}_{uuid.uuid4().hex[:8]}"
    database = scratch_database(admin, name)
    server = None
    try:
        subprocess.run([sys.executable, "-m", "gotobeds_app.db", "migrate"], cwd=ROOT / "app", env=environment(database),
                       check=True, capture_output=True)
        edge = ""
        if serve:
            server, edge = start_api(database)
        yield database, edge
    finally:
        if server is not None:
            server.terminate()
            server.wait()
        drop_database(admin, name)


def capture(cset: CaptureSet, script: Path, admin: str) -> dict[str, str]:
    """Every fixture a run of `script` writes, by path under the test directory, normalised."""
    with tempfile.TemporaryDirectory() as out, empty_database(admin, cset.kind == "edge") as (database, edge):
        for d in {p.parent.relative_to(TEST) for p in TEST.glob("*/fixtures/")}:
            (Path(out) / d / "fixtures").mkdir(parents=True)
        argv = {"edge": [edge, out, database], "process": [database, out], "engine": [out]}[cset.kind] + ([cset.part] if cset.part else [])
        run = subprocess.run([sys.executable, str(script), *argv], cwd=ROOT / "app", env=environment(database), capture_output=True, text=True)
        if run.returncode:
            raise CaptureFailed(f"{cset.name}: {script.name} failed: {run.stderr[-600:]}")
        found = {str(p.relative_to(out)): p.read_text() for p in Path(out).rglob("*.json")}
    if len(found) < cset.fewest:
        raise CaptureFailed(f"{cset.name}: only {len(found)} fixtures captured")
    return normalise(cset, found)


def control(cset: CaptureSet, admin: str) -> dict[str, str]:
    """A capture from a copy of the set's script dealt from another seed, at the script's depth (it finds app/ by that)."""
    source = cset.script.read_text()
    found = SEED_LINE.search(source)
    assert found, f"{cset.name}: capture.py names no SEED"
    with tempfile.TemporaryDirectory() as other:
        changed = Path(other) / cset.script.relative_to(ROOT)
        changed.parent.mkdir(parents=True)
        changed.write_text(SEED_LINE.sub(f"SEED = {int(found.group(1)) + 1}", source, count=1))
        return capture(cset, changed, admin)


def moved(a: dict[str, str], b: dict[str, str]) -> list[str]:
    return sorted(k for k in a.keys() | b.keys() if a.get(k) != b.get(k))


def stale(cset: CaptureSet, fresh: dict[str, str]) -> list[str]:
    """The captured files whose committed copy is missing or differs, both normalised."""
    missing = sorted(k for k in fresh if not (TEST / k).exists())
    committed = normalise(cset, {k: (TEST / k).read_text() for k in fresh if k not in missing})
    return missing + sorted(k for k, text in committed.items() if text != fresh[k])


def check(cset: CaptureSet, admin: str, seen: set[str]) -> tuple[bool, str]:
    with ThreadPoolExecutor(3) as pool:
        runs = [pool.submit(capture, cset, cset.script, admin), pool.submit(capture, cset, cset.script, admin)]
        if not cset.fixed_route:
            runs.append(pool.submit(control, cset, admin))
        first, second, *rest = (run.result() for run in runs)
    seen.update(first)
    drift = moved(first, second)
    if drift:
        return False, f"{cset.name}: two captures of one tree differ in {len(drift)} fixtures: {drift[:5]}"
    behind = stale(cset, first)
    if behind:
        return False, (f"{cset.name}: the committed fixtures differ from a fresh capture in {len(behind)} of {len(first)} files: "
                       f"{behind[:5]}; recapture them")
    if cset.fixed_route:
        return True, f"{cset.name}: {len(first)} fixtures identical across two captures and the committed files; no control (its route needs its SEED)"
    shifted = moved(first, rest[0])
    if cset.seeded and not shifted:
        return False, f"{cset.name}: the control (another SEED) moved no fixture, so the capture does not use its seed"
    if not cset.seeded and shifted:
        return False, (f"{cset.name}: the control (another SEED) moved {shifted[:5]}, so its answers read the seed: "
                       "mark the set seeded in tools/capture_sets.py")
    return True, (f"{cset.name}: {len(first)} fixtures identical across two captures and the committed files; "
                  f"the control moved {len(shifted)}" + ("" if cset.seeded else ", as a set whose answers do not read the seed"))


def main(argv: list[str]) -> int:
    sets = SETS
    if "--slice" in argv:
        touched = json.loads(Path(argv[argv.index("--slice") + 1]).read_text())
        sets, left = slice_sets(SETS, touched["paths"])
        print(f"capture slice: {', '.join(c.name for c in sets)}; touched and left to the nightly: "
              f"{', '.join(c.name for c in left) or 'none'}", flush=True)
    admin = os.environ["GOTOBEDS_TEST_PG"]
    failed = 0
    seen: set[str] = set()
    for cset in sets:
        try:
            ok, line = check(cset, admin, seen)
        except CaptureFailed as ex:
            ok, line = False, str(ex)
        print(("capture check ok: " if ok else "") + line, flush=True)
        failed += not ok
    orphans = [] if "--slice" in argv else uncaptured(seen)
    if orphans:
        print(orphan_message(orphans), flush=True)
    return 1 if failed or orphans else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
