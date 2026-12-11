"""A thread or marsh line is said in some run of the sweep, or it is held (docs/decisions/counter.md, "The front room's
ordinary customers"). The runs are the sweep's steered and paced ones, the same as the feast check
(`reached.py`, `check_feast_lines`), so the check adds no run. A line said in no run fails unless `news/held.json` holds it
under an issue with a reason; a held line that is said, or that is no longer a thread or marsh line, fails as stale. The
list may only shrink, the way `content/marks/held.json` does."""

import json
from collections.abc import Iterable, Mapping
from pathlib import Path

from gotobeds_app.engine import World

from ...run import Failure, Run
from ...violation import Violation
from ..reached import CONTENT_REACHED

HELD_FILE = Path(__file__).with_name("held.json")
HELD_TAGS = ("thread", "marsh")


def load_held(path: Path = HELD_FILE) -> dict[str, tuple[int, str]]:
    """Each held line with its issue and its reason."""
    return {str(h["line"]): (int(h["issue"]), str(h["reason"])) for h in json.loads(path.read_text())["held"]}


def _lines(world: World) -> dict[str, str]:
    """Each thread or marsh line, with the villager whose it is, in content order."""
    return {n.line: p.id for p in world.content.villagers for n in p.news if n.tag in HELD_TAGS}


def check_news_lines(world: World, runs: Iterable[Run], held: Mapping[str, tuple[int, str]] | None = None) -> tuple[Failure, ...]:
    """One failure per thread or marsh line that no run of `runs` said and `held` does not hold. A sweep shard reports it
    as absent: it stands only when every shard's runs missed the line (`tools/check_sweep_summaries.py`)."""
    held = load_held() if held is None else held
    said = {line for run in runs for _, line, _ in run.state.said}
    out = [f"{line}, {who}'s thread or marsh line, was said in no run and is not held in news/held.json"
           for line, who in _lines(world).items() if line not in said and line not in held]
    return tuple(Failure(0, "reached", Violation(CONTENT_REACHED, d), ()) for d in out)


def check_held_lines(world: World, runs: Iterable[Run], held: Mapping[str, tuple[int, str]] | None = None) -> tuple[Failure, ...]:
    """One failure per held line that a run of `runs` said, and per held line that is no thread or marsh line. Either
    stands on one shard's runs alone, so it is never reported as absent."""
    held = load_held() if held is None else held
    said = {line for run in runs for _, line, _ in run.state.said}
    lines = _lines(world)
    out = [f"{line} is held under #{issue} and was said in a run: take it off news/held.json" for line, (issue, _) in held.items()
           if line in lines and line in said]
    out += [f"{line} is held in news/held.json and is no thread or marsh line" for line in held if line not in lines]
    return tuple(Failure(0, "reached", Violation(CONTENT_REACHED, d), ()) for d in out)
