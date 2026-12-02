"""The command line: `python -m gotobeds_app.sim [--seeds N] [--days D] [--jobs J] [--floor | --reach]`."""

import argparse
import logging
from collections.abc import Sequence

from .. import logs
from gotobeds_app.content import Library, load_content
from gotobeds_app.content.ceilings import built, shipped, spread

from .branches import check_branches, check_floor, check_names, check_reached, check_shop, check_term_bands
from .content.cases import check_cases
from .players import PLAYERS
from .report import (LOG, print_branch, print_failure, print_floor, print_named, print_not_checked, print_reach,
                     print_reached, print_repeats, print_run, print_shop, print_sizes)
from .run import Failure, Run, play
from .sitting import Sitter
from .content.weather import check_weather
from .policies import measure


def target_day(library: Library) -> int:
    """The day after the last played day: every day the story fills is reached and left."""
    return max((d.day for d in library.content.days.played), default=1) + 1


def plain_pools(library: Library) -> dict[str, int]:
    """Per calendar season, how many ordinary vignettes a wait can say."""
    idle = library.content.idle
    return {} if idle is None else {s.id: len(idle.pool(False, s.id)) for s in library.calendar.seasons}


def simulate(library: Library, seeds: int, days: int | None, jobs: int = 1) -> list[Failure]:
    """Plays seeds 1..`seeds` with each player to `days` (default `target_day`), and with a player who sits an hour in
    every slot that offers it (`sitting.py`), and with the player who never opens the back room (`branches/shop.py`), then every branch and every name on Ebba's list (`branches/`), printing as
    it goes; last, every visit and case reached by one of those steered runs (`branches/reached.py`)."""
    target = days if days is not None else target_day(library)
    world = library.world()
    failures = [Failure(0, "cases", v, ()) for v in [*check_cases(library), *check_weather(library.calendar)]]
    for failure in failures:
        print_failure(failure)
    for seed in range(1, seeds + 1):
        for player in PLAYERS:
            run = play(library, seed, player, target)
            print_run(run, world)
            failures += run.failures
        sitter = play(library, seed, "sitter", target, using=Sitter())
        print_run(sitter, world)
        print_repeats(sitter, plain_pools(library))
        failures += sitter.failures
        shut = check_shop(library, seed, target)
        print_shop(seed, shut)
        failures += shut
    steered: list[Run] = []
    for branch in (*check_branches(library, jobs=jobs), *check_term_bands(library, world)):
        print_branch(branch)
        failures += branch.failures
        steered.append(branch.run)
    for named in check_names(library):
        print_named(named)
        failures += named.failures
        steered.append(named.run)
    unreached = check_reached(world, steered)
    print_reached(world, len(steered), unreached)
    failures += unreached
    print_not_checked()
    return failures


def reach(library: Library, seeds: int) -> list[Failure]:
    """Each working's size plan against what is built (`content/ceilings/`), then how often each player policy's runs
    reach each ending (`policies/`), printed, never a failure; the failures are the invariants its runs broke."""
    world, failures = library.world(), list[Failure]()
    print_sizes(spread(shipped(), built(library.content, library.cases, library.callings, library.threadings,
                                        library.unthreadings, library.forgettings)))
    for measured in measure(library, seeds):
        print_reach(measured, world)
        failures += measured.failures
    return failures


def floor(library: Library) -> list[Failure]:
    """The route floor (`branches/floor.py`), printing each target and visit let go, then every failure."""
    checked = check_floor(library)
    for f in checked.floors:
        print_floor(f)
    for failure in checked.failures:
        print_failure(failure)
    return list(checked.failures)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m gotobeds_app.sim")
    parser.add_argument("--seeds", type=int, default=3, help="seeds 1..N, each played by every player")
    parser.add_argument("--days", type=int, default=None, help="play until this day (default: past the last played day)")
    parser.add_argument("--floor", action="store_true", help="run only the route floor (the nightly runs it on its own)")
    parser.add_argument("--reach", action="store_true",
                        help="run only the player policies' reach readout, seeds 1..N each (the nightly runs it on its own)")
    parser.add_argument("--jobs", type=int, default=1,
                        help="processes the branch runs are played across (the pull request's sim-sweep passes its runner's cores)")
    args = parser.parse_args(argv)
    logs.setup()
    library = load_content()
    failures = floor(library) if args.floor else reach(library, args.seeds) if args.reach else simulate(library, args.seeds, args.days, args.jobs)
    logs.emit(LOG, logging.INFO if not failures else logging.ERROR, "sim.done", seeds=0 if args.floor else args.seeds,
              floor=args.floor, reach=args.reach, violations=len(failures))
    return 1 if failures else 0
