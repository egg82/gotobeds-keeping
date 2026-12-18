"""The other half of `python -m gotobeds_app.sim --reach --shard I/N --summary FILE`: every reach leg writes its summary
(`app/gotobeds_app/sim/sweep/reach_summary.py`), and this takes those files, fails unless they are every shard of one split,
and judges the sum once: the reach floor, the news ledger's `reach` holds and the close's common scenes. Run it from app/ with `PYTHONPATH=.`.

    PYTHONPATH=. python ../tools/check_reach_summaries.py reach-1/summary.json reach-2/summary.json ..."""

import sys
from pathlib import Path

from gotobeds_app import logs
from gotobeds_app.content import load_content
from gotobeds_app.sim.report import LOG
from gotobeds_app.sim.sweep.reach_summary import judge, problems, read, total, total_exempt, total_shown


def main(paths: list[str]) -> int:
    logs.setup()
    legs = [read(Path(p).read_text()) for p in paths]
    found = problems(legs)
    for line in found:
        print(line, flush=True)
    if found:
        return 1
    failures = judge(load_content().world(), legs[0].seeds, total(legs), frozenset(line for leg in legs for line in leg.said),
                     total_shown(legs), total_exempt(legs))
    logs.info(LOG, "sim.reach_combined", legs=len(legs), seeds=legs[0].seeds, violations=len(failures))
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
