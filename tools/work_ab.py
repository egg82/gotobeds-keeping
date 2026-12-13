"""Fails a pull request that makes the content load, a played command or a replayed command do markedly more work than
at its merge base (docs/engineering/writing-code.md, "Scope and test budget"). Work is counted, not timed: the Python
function calls cProfile sees in three fixed workloads, so a busy runner cannot move it and the two trees need not run on
the same machine.

- `load`: reading and checking the shipped content (`services.shipped()`).
- `play`: calls per command of one unchecked seeded play of `COMMANDS` commands (seed 0, the obliging player).
- `replay`: calls per command of replaying that play's log from a new game (`engine.apply` only).

    cd app && python ../tools/work_ab.py probe                     # this tree's counts, as JSON
    cd app && python ../tools/work_ab.py compare <merge-base>/app   # both trees' counts; exit 1 past RATIO

Each tree is probed in its own process with its own `app/` on the path and a fixed hash seed."""

import json
import os
import subprocess
import sys
import time
from pathlib import Path

COMMANDS = 300
RATIO = 2.0
"""Measured on main from 2026-12-03 to 12-12. Sampled about every 20 commits, no two samples without #830 between them
differ by more than 1.63x on any workload; every commit of the steepest stretch (12-06) was probed, and its largest
rise was 1.52x on `replay` (#666, which writes each once-said line to the state). #830, which solved every releasing's
plans from scratch at load, was 8.15x on `load` against its parent."""
WORKLOADS = ("load", "play", "replay")


def probe() -> dict[str, float]:
    import cProfile
    import pstats

    from gotobeds_app.engine import apply, new_game
    from gotobeds_app.services import shipped
    from gotobeds_app.sim import play

    def counted(work: cProfile.Profile) -> int:
        return int(getattr(pstats.Stats(work), "total_calls"))

    pr = cProfile.Profile()
    library = pr.runcall(shipped)
    world = library.world()
    load = counted(pr)
    pr = cProfile.Profile()
    run = pr.runcall(play, library, 0, "obliging", 100_000, max_steps=COMMANDS, checked=False)
    played = counted(pr)

    def replay() -> None:
        state = new_game(0, world)
        for command in run.log:
            state = apply(state, command, world)
    pr = cProfile.Profile()
    pr.runcall(replay)
    n = len(run.log)
    return {"load": load, "play": played / n, "replay": counted(pr) / n}


def over(base: dict[str, float], head: dict[str, float]) -> list[str]:
    """The workloads whose count at `head` is more than `RATIO` times their count at `base`."""
    return [w for w in WORKLOADS if head[w] > RATIO * base[w]]


def _probe_in(app: Path) -> dict[str, float]:
    env = {**os.environ, "PYTHONPATH": str(app), "PYTHONHASHSEED": "0"}
    out = subprocess.run([sys.executable, str(Path(__file__).resolve()), "probe"], cwd=app, env=env, check=True,
                         capture_output=True, text=True).stdout
    return json.loads(out.splitlines()[-1])


def main(argv: list[str]) -> int:
    if argv == ["probe"]:
        print(json.dumps(probe()))
        return 0
    if len(argv) != 2 or argv[0] != "compare":
        print(__doc__)
        return 2
    start = time.monotonic()
    print(f"event=work_ab.start base={argv[1]}")
    base, head = _probe_in(Path(argv[1]).resolve()), _probe_in(Path.cwd())
    found = over(base, head)
    for w in WORKLOADS:
        print(f"event=work_ab.workload name={w} base={base[w]:.0f} head={head[w]:.0f} ratio={head[w] / base[w]:.2f} "
              f"limit={RATIO} over={w in found}")
    print(f"event=work_ab.done workloads={len(WORKLOADS)} over={len(found)} duration_s={time.monotonic() - start:.1f}")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
