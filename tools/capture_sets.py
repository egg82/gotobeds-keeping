"""The client's capture sets that tools/check_capture.py holds to a fresh capture, and the fields each lets vary.

Each set's capture.py writes under the test directory it is given (app/client/test when recapturing) and deals every
save from its `SEED`. How it is run is its `kind`: "edge" scripts talk to a running API (`<edge> <test dir> <database>`),
"process" scripts run the app in process (`<database> <test dir>`), "engine" scripts call the engine alone (`<test dir>`).
Only the counter's answers read the seed today; the others pin it anyway, so an answer that starts to read it stays
the same on a recapture, and the check says when that happens.
A committed JSON file no set writes goes in `BY_HAND` with its reason, or the check fails.
The sound capture is not a set: it reads a cut asset set, which only the sites' assets volumes hold. Nor is the trace
capture under app/tests, which needs a live Loki; those fixtures feed a Python test, not the client, so the check leaves app/tests alone."""

import re
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

TEST = Path(__file__).resolve().parents[1] / "app" / "client" / "test"
SAVE_ID = re.compile(r'"save_id": \d+')
STAMP = re.compile(r'("(?:created_at|updated_at)": )"([^"]+)"')
CODE = re.compile(r'("code": )"([A-Z0-9]{4}-[A-Z0-9]{4})"')


@dataclass(frozen=True)
class CaptureSet:
    name: str
    kind: str
    fewest: int  # a capture writing fewer files than this failed part-way
    seeded: bool  # whether any answer it captures reads the save's seed (the check holds this both ways)
    varies: tuple[str, ...] = ()  # "save_id", "stamps", "codes": what a recapture of unchanged code may change
    fixed_route: bool = False  # its recorded route is valid only for its SEED, so the control (another SEED) cannot play it
    folder: str = ""  # where its capture.py lives under the test directory, when not <name>/fixtures

    @property
    def script(self) -> Path:
        return TEST / (self.folder or f"{self.name}/fixtures") / "capture.py"


SETS = (
    # The counter capture plays its saves on one account, deleting each before the next, so its ids are the database's.
    CaptureSet("counter", "edge", 50, True, ("save_id",)),
    # The front shows saves' times and a transfer code, which the server takes from its clock and a random source.
    CaptureSet("front", "edge", 17, False, ("stamps", "codes")),
    # The back-room sets play the shipped content over the database they are given, which a recapture by hand has written to;
    # the player's choices and what the shipped content deals both read the save's seed.
    CaptureSet("bottle", "process", 4, True, ("save_id",)),
    CaptureSet("forgetting", "process", 3, True, ("save_id",)),
    CaptureSet("unthreading", "process", 3, True, ("save_id",)),
    CaptureSet("assessor", "engine", 4, False),
    CaptureSet("terms", "edge", 1, False, ("save_id",), fixed_route=True),
    CaptureSet("give_way", "edge", 1, False, ("save_id",), fixed_route=True),
    # The end card's state: a route on file played in process to Nine nights' end card, appended to one save.
    CaptureSet("endcard", "edge", 1, False, ("save_id",), fixed_route=True),
    # The End sheet's preview while a lapsed commission's object stays: seed 8's obliging player to Wat's First, in process.
    CaptureSet("stay", "process", 2, False, fixed_route=True, folder="counter/fixtures/stay"),
)

# Committed JSON that no set's capture writes, each with why it needs none.
BY_HAND: dict[str, str] = {
    "bottle/fixtures/readings.json": "generated from the rules; tests/minigames/bottle/test_client_readings.py holds it to them",
    "diagnosis/fixtures/readings.json": "generated from the rules; tests/minigames/diagnosis/test_client_readings.py holds it to them",
    "forgetting/fixtures/readings.json": "generated from the rules; tests/minigames/forget/test_client_readings.py holds it to them",
    "threading/fixtures/readings.json": "generated from the rules; tests/minigames/ring/test_client_readings.py holds it to them",
    "unthreading/fixtures/first.json": "a hand-made releasing table (tests/minigames/unthread/sample.py), which the surface tests "
    "drive the rules with; the API serves a table only for a case its world holds, and no shipped case is this one",
    "unthreading/fixtures/readings.json": "generated from the rules; tests/minigames/unthread/test_client_readings.py holds it to them",
    "sound/fixtures/sizes.json": "read from a cut asset set's manifest, which only the sites' assets volumes hold (its capture.py takes that set)",
    "counter/fixtures/walked_day150_full_stock.json": "a captured day-150 walk with its stock raised to every ingredient "
    "and remedy the content holds, which no walk reaches; render/jars/tall-stock.mjs reads only its stock trays",
}


def _stamps(files: dict[str, str]) -> dict[str, str]:
    """Each time replaced by its rank among the set's times, so equal times stay equal and the order stays the order."""
    seen = {m.group(2) for text in files.values() for m in STAMP.finditer(text)}
    rank = {v: i for i, v in enumerate(sorted(seen, key=lambda v: datetime.fromisoformat(v.replace("Z", "+00:00"))))}
    return {k: STAMP.sub(lambda m: f'{m.group(1)}"t{rank[m.group(2)]}"', text) for k, text in files.items()}


def _codes(files: dict[str, str]) -> dict[str, str]:
    """Each transfer code replaced by the order it first appears in, so a code repeated stays the same code."""
    order: dict[str, int] = {}
    for k in sorted(files):
        for m in CODE.finditer(files[k]):
            order.setdefault(m.group(2), len(order))
    return {k: CODE.sub(lambda m: f'{m.group(1)}"code{order[m.group(2)]}"', text) for k, text in files.items()}


def normalise(cset: CaptureSet, files: dict[str, str]) -> dict[str, str]:
    if "save_id" in cset.varies:
        files = {k: SAVE_ID.sub('"save_id": 0', text) for k, text in files.items()}
    if "stamps" in cset.varies:
        files = _stamps(files)
    if "codes" in cset.varies:
        files = _codes(files)
    return files
