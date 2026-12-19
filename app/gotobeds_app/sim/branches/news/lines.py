"""A thread or marsh line is said in some run of the sweep, or it is held (docs/decisions/counter.md, "The front room's
ordinary customers"). The runs are the sweep's steered and paced ones, the same as the feast check
(`reached.py`, `check_feast_lines`), so the check adds no run; the nightly's `--seeds N` adds its seeded runs and its
`--reach` plays only its policies' runs. A line said in no run fails unless `news/held.json` holds it under an issue with a
reason; a held line that is said, or that is no longer a thread or marsh line, fails as stale. A hold may name the one
sweep (`"seeds"` or `"reach"`) whose runs say the line: the other sweeps leave it alone, and that sweep fails if its runs
miss it. The list may only shrink, the way `content/marks/held.json` does."""

import json
from collections.abc import Iterable, Mapping, Set
from pathlib import Path
from typing import Literal, NamedTuple

from gotobeds_app.engine import World

from ...run import Failure, Run
from ...violation import Violation
from ..reached import CONTENT_REACHED

HELD_FILE = Path(__file__).with_name("held.json")
HELD_TAGS = ("thread", "marsh", "answer", "premise")

Sweep = Literal["pr", "seeds", "reach"]
"""`--seeds 0` (the pull request's), `--seeds N` (the nightly's: that plus the seeded runs), or `--reach`."""


class Held(NamedTuple):
    issue: int
    reason: str
    sweep: str | None = None
    """The one sweep whose runs say the line, or None for a line no sweep says."""


def load_held(path: Path = HELD_FILE) -> dict[str, Held]:
    """Each held line with its issue, its reason and the sweep that reaches it."""
    return {str(h["line"]): Held(int(h["issue"]), str(h["reason"]), h.get("sweep")) for h in json.loads(path.read_text())["held"]}


def load_hold_seeds(path: Path = HELD_FILE) -> int:
    """The seeds of the `--reach` sweep the lines held for it were measured over."""
    return int(json.loads(path.read_text())["reach_seeds"])


def said_by(runs: Iterable[Run]) -> frozenset[str]:
    """Every line some run of `runs` said."""
    return frozenset(line for run in runs for _, line, _ in run.state.said)


def _lines(world: World) -> dict[str, str]:
    """Each thread or marsh line, with the villager whose it is, in content order."""
    return {n.line: p.id for p in world.content.villagers for n in p.news if n.tag in HELD_TAGS}


def check_news_lines(world: World, said: Set[str], held: Mapping[str, Held] | None = None, sweep: Sweep = "pr") -> tuple[Failure, ...]:
    """One failure per thread or marsh line that no run said (`said`, the lines the sweep's runs said) and `held` does not hold, and per line held for
    `sweep` that its runs missed. `--reach` plays only its policies, so it answers only for the lines held for it. The caller judges `--reach` only at `load_hold_seeds`, the seed count the holds were measured at. A sweep
    shard reports it as absent: it stands only when every shard's runs missed the line (`tools/check_sweep_summaries.py`)."""
    held = load_held() if held is None else held
    out = [f"{line}, {who}'s thread or marsh line, was said in no run and is not held in news/held.json"
           for line, who in _lines(world).items() if line not in said and line not in held and sweep != "reach"]
    out += [f"{line} is held in news/held.json as said on the {sweep} sweep, and no run of it said it"
            for line, h in held.items() if h.sweep == sweep and line in _lines(world) and line not in said]
    return tuple(Failure(0, "reached", Violation(CONTENT_REACHED, d), ()) for d in out)


def check_held_lines(world: World, said: Set[str], held: Mapping[str, Held] | None = None) -> tuple[Failure, ...]:
    """One failure per line held as said by no sweep that a run said, and per held line that is no thread or
    marsh line. Either stands on one shard's runs alone, so it is never reported as absent."""
    held = load_held() if held is None else held
    lines = _lines(world)
    out = [f"{line} is held under #{h.issue} and was said in a run: take it off news/held.json" for line, h in held.items()
           if line in lines and line in said and h.sweep is None]
    out += [f"{line} is held in news/held.json and is no thread or marsh line" for line in held if line not in lines]
    return tuple(Failure(0, "reached", Violation(CONTENT_REACHED, d), ()) for d in out)
