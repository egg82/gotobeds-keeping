"""Writes the checkpoint gates' committed data, from app/: `python -m tests.checkpoint_contract.write ids` adds the
shipped content's ids to `ids.json` (it never takes one out), and `... write golden` stores the golden checkpoints of
this build's FORMAT under `golden/<FORMAT>/`, refusing when that format already has them: a format's goldens are what
its checkpoints looked like, written once."""
import json
import sys
from pathlib import Path

from gotobeds_app import engine
from gotobeds_app.services import shipped
from gotobeds_app.sim import play
from tests.checkpoint_contract.held import MANIFEST, grown, ids_now, manifest

GOLDEN = Path(__file__).with_name("golden")
RUNS = ((1, "diligent", 3), (2, "obliging", 40), (5, "obliging", 200))
"""Seed, simulator player and day: early, mid-year and past an ending. Each run gives its last state and the one along
the way with the most work owed, rings hung and beats behind it in the slot."""


def write_ids(path: Path = MANIFEST, world: engine.World | None = None) -> None:
    """Adds `world`'s ids (the shipped content's by default) to the record at `path`; never takes one out."""
    old = manifest(path) if path.exists() else {}
    now = ids_now(shipped().world() if world is None else world)
    path.write_text(json.dumps({k: sorted(v) for k, v in grown(old, now).items()}, indent=1) + "\n")


def write_golden() -> None:
    here = GOLDEN / str(engine.FORMAT)
    if here.exists():
        sys.exit(f"{here} exists: a format's goldens are written once")
    here.mkdir(parents=True)
    world = shipped().world()
    for seed, player, day in RUNS:
        states = [engine.new_game(seed, world)]
        for command in play(shipped(), seed, player, day, checked=False).log:
            states.append(engine.apply(states[-1], command, world))
        busiest = max(states, key=lambda s: (len(s.ledger), len(s.wall), s.beat))
        for name, state in (("end", states[-1]), ("busiest", busiest)):
            wired = json.dumps(engine.state_to_wire(state), sort_keys=True)
            (here / f"{player}-{seed}-day{day}-{name}.json").write_text(wired + "\n")


if __name__ == "__main__":
    {"ids": write_ids, "golden": write_golden}[sys.argv[1]]()
