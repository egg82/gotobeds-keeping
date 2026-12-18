"""What a `--reach` shard writes (`--summary`), and the one judgement of the whole sweep made from every shard's file
(`tools/check_reach_summaries.py`): the reach floor, the news ledger's `reach` holds and the close's common scenes
(`scenes/judged_closes.py`) ask about all of a sweep's runs, which a shard sees a share of, so a shard writes its counts and
the lines its runs said, and `judge` reads their sum."""

import json
from collections import Counter
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path

from gotobeds_app.engine import World

from ... import logs
from ..branches.news.lines import check_held_lines, check_news_lines, load_hold_seeds
from ..policies.reach_floor import floor_failures, load_reach_floor, share
from ..report import LOG, print_failure, print_reach_floor
from ..run import Failure
from ..scenes.judged_closes import close_failures, load_judged_closes
from .shard import Shard


@dataclass(frozen=True)
class Leg:
    shard: str
    seeds: int
    rows: dict[str, tuple[int, int]]
    said: frozenset[str]
    shown: dict[str, int]
    """Per scene of the close, the shard's runs that showed it."""
    exempt: dict[str, int] = field(default_factory=dict[str, int])


def write(path: Path, shard: Shard, seeds: int, rows: dict[str, tuple[int, int]], said: frozenset[str],
          shown: Mapping[str, int], exempt: dict[str, int] | None = None) -> None:
    path.write_text(json.dumps({"shard": str(shard), "seeds": seeds, "rows": rows, "said": sorted(said),
                                "shown": dict(shown), "exempt": exempt or {}}))


def read(text: str) -> Leg:
    raw = json.loads(text)
    return Leg(str(raw["shard"]), int(raw["seeds"]), {str(k): (int(v[0]), int(v[1])) for k, v in raw["rows"].items()},
               frozenset(str(x) for x in raw["said"]), {str(k): int(v) for k, v in raw["shown"].items()},
               {str(k): int(v) for k, v in raw.get("exempt", {}).items()})


def problems(legs: Sequence[Leg]) -> list[str]:
    """What is wrong with the legs taken together: not every shard of one split, or runs of different seeds or rows."""
    counts = {leg.shard.partition("/")[2] for leg in legs}
    indexes = sorted(int(leg.shard.partition("/")[0]) for leg in legs)
    if not legs or indexes != list(range(1, len(legs) + 1)) or counts != {str(len(legs))}:
        return [f"shards {[leg.shard for leg in legs]} are not every shard of one split"]
    found = [] if len({leg.seeds for leg in legs}) == 1 else ["the shards played different seed counts"]
    return found + ([] if all(leg.rows.keys() == legs[0].rows.keys() for leg in legs) else ["the shards played different rows"])


def total(legs: Sequence[Leg]) -> dict[str, tuple[int, int]]:
    """Each row's runs that reached its ending and runs played, over every shard."""
    return {row: (sum(leg.rows[row][0] for leg in legs), sum(leg.rows[row][1] for leg in legs)) for row in legs[0].rows}


def total_shown(legs: Sequence[Leg]) -> dict[str, int]:
    """Each close scene's runs that showed it, over every shard."""
    return dict(sum((Counter(leg.shown) for leg in legs), Counter[str]()))


def total_exempt(legs: Sequence[Leg]) -> dict[str, int]:
    """Each policy's forks forgiven for a book absence decided after the acceptance (`guarantee/exempt.py`), over every shard."""
    return {run: sum(leg.exempt.get(run, 0) for leg in legs) for run in sorted({run for leg in legs for run in leg.exempt})}


def judge(world: World, seeds: int, rows: dict[str, tuple[int, int]], said: frozenset[str],
          shown: Mapping[str, int], exempt: dict[str, int] | None = None) -> list[Failure]:
    """The sweep's reach floor, its news holds and the close's common scenes over its `seeds` seeds, logged; each only at
    the count of seeds it was measured or is judged at: the floor's, the holds' and the scenes' own."""
    for run, n in sorted((exempt or {}).items()):
        logs.info(LOG, "sim.reach_exempt", policy=run, forks_forgiven=n)
    for row, (reached, runs) in sorted(rows.items()):
        logs.info(LOG, "sim.reach_row", row=row, reached=reached, runs=runs, share=share(reached, runs) if runs else None)
    floor = load_reach_floor()
    held = floor_failures(rows, seeds, floor)
    print_reach_floor(seeds, floor[0], held)
    hold_seeds = load_hold_seeds()
    judged = seeds == hold_seeds
    news = [*(check_news_lines(world, said, sweep="reach") if judged else ()), *check_held_lines(world, said)]
    logs.info(LOG, "sim.reach_holds", seeds=seeds, hold_seeds=hold_seeds, checked=str(judged).lower(), violations=len(news))
    listed = load_judged_closes()
    unshown = close_failures(shown, seeds, listed)
    logs.info(LOG, "sim.reach_closes", seeds=seeds, list_seeds=listed.seeds, checked=str(seeds == listed.seeds).lower(),
              scenes=len(listed.reach), fewest=min((shown.get(s, 0) for s in listed.reach), default=0), violations=len(unshown))
    for failure in (*news, *unshown):
        print_failure(failure)
    return held + news + unshown
