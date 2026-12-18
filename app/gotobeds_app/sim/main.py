"""The command line: `python -m gotobeds_app.sim [--seeds N] [--days D] [--jobs J] [--floor | --reach | --aims |
--endings | --imperfect | --refusing]`."""

import argparse
import logging
from functools import reduce
from collections.abc import Sequence
from pathlib import Path

from .. import logs
from gotobeds_app.content import Library, load_content
from gotobeds_app.content.ceilings import built, shipped, spread

from .branches.shop import PLAYER as SHOP_PLAYER
from .branches import check_asked, check_branches, check_floor, check_feast_lines, check_introductions, check_held_lines, check_names, check_news_lines, check_reached, said_by, check_shop, check_term_bands
from .content.cases import check_cases
from .players import PLAYERS
from .story.cobb.report import print_cobb_again
from .report import (LOG, print_answers, print_asked, print_branch, print_customers, print_failure, print_floor, print_held, print_history, print_introduced, print_marks, print_named, print_news, print_nights, print_slept, print_not_checked,
                     print_guaranteed, print_refusing, print_pace, print_reach, print_reached, print_repeats, print_run, print_shop, print_measured_sample, print_sizes, print_squeeze, print_taking, print_pays)
from .run import Failure, Run, play
from .guarantee.refusing import failures as refusing_failures, refuse_everything
from .guarantee.runs import imperfect_runs
from .story.close import shown
from .story.history import check_history, shown_entries
from .story.marks import density_failures, load_floor, measure_density
from .story.pace import pace_failures, step_failures, years_failures
from .scenes import check_assessor, check_ending_scenes
from .content.weather import check_weather
from .policies import Taken, measure
from .policies.load import load_policies
from .policies.reach_floor import aimed_counts, exempt_counts
from .sweep.reach_summary import judge, write as write_reach_summary
from .sweep.shard import active, owned, parse, sliced, use
from .sweep.slice import FLOOR_CAP, SWEEP_CAP, Slice, read as read_touched
from .sweep.summary import write as write_summary
from .branches.pool import Forked
from .branches.floor import shard_targets
from .branches.takings.check import check_takings, shard_items
from gotobeds_app.engine import World


def target_day(library: Library) -> int:
    """The day after the last played day: every day the story fills is reached and left."""
    return max((d.day for d in library.content.days.played), default=1) + 1


def plain_pools(library: Library) -> dict[str, int]:
    """Per calendar season, how many ordinary vignettes a slot can close on."""
    idle = library.content.idle
    return {} if idle is None else {s.id: len(idle.pool(False, s.id)) for s in library.calendar.seasons}


def customer_pools(library: Library) -> dict[str, int]:
    """Per calendar season, how many villager-and-problem pairs the ordinary customers are drawn from."""
    pool = library.content.customers
    return {} if pool is None else {s.id: len(pool.of(s.id)) for s in library.calendar.seasons}


def seeded(library: Library, job: tuple[int, int]) -> tuple[tuple[Run, ...], tuple[Failure, ...]]:
    """Seed `job[0]` played to day `job[1]` by each player, each acceptance forked (`guarantee/`), then by the player who
    never opens the back room; a sharded sweep plays only the runs its shard owns (`sweep/shard.py`)."""
    seed, target = job
    return (tuple(play(library, seed, player, target, forks=True) for player in PLAYERS if owned(seed, player)),
            check_shop(library, seed, target) if owned(seed, SHOP_PLAYER) else ())


def named_pace_failures(world: World, paced: tuple[Run, ...], pace: Sequence[Failure], absent: list[Failure] | None = None) -> list[Failure]:
    """The pace, step and years failures of the paced runs, each logged as it is counted; with `absent` given, the scenes
    that came in none of this shard's paced runs go there instead."""
    counted_failures = [*pace, *step_failures(world, paced, absent=absent), *years_failures(world, paced, absent)]
    for failure in counted_failures:
        print_failure(failure)
    return counted_failures


def simulate(library: Library, seeds: int, days: int | None, jobs: int = 1,
             absent: list[Failure] | None = None) -> list[Failure]:
    """Plays seeds 1..`seeds` with each player to `days` (default `target_day`), printing each run's vignette and customer repeats,
    and with the player who never opens the back room (`branches/shop.py`), a seed to a process of `jobs`, then the shop's introductions
    (`branches/introduced.py`), then every branch and every name on Ebba's list (`branches/`), printing as
    it goes, and where the policies that name it leave Ebba's figure (`story/pace.py`), and each policy's story weeks with no
    mark against its floor (`story/marks.py`); then every visit and case reached by one of those steered runs, and every customer on a day asking for ones who ask wrong asking wrong (`branches/reached.py`), and every
    entry a meeting or a beat shown writes, written in one of the policies' runs (`story/history.py`); last, Cobb's stage
    scenes and Wat's warning on the work-hard schedule (`scenes/assessor.py`). With `absent` given, the shard's steered runs are
    only its own, so what none of them reached is put there for `tools/check_sweep_summaries.py`, not counted as a failure."""
    target = days if days is not None else target_day(library)
    world = library.world()
    failures = [Failure(0, "cases", v, ()) for v in [*check_cases(library), *check_weather(library.calendar)]]
    for failure in failures:
        print_failure(failure)
    rolled: list[Run] = []
    with Forked(library, jobs) as pool:
        for seed, (runs, shut) in zip(range(1, seeds + 1), pool.each(seeded, [(s, target) for s in range(1, seeds + 1)]), strict=True):
            rolled += runs
            for run in runs:
                print_run(run, world)
                print_nights(run)
                print_slept(run)
                print_cobb_again(run, world)
                print_pays(run, world)
                print_repeats(run, plain_pools(library))
                print_customers(run, customer_pools(library))
                print_news(run)
                failures += run.failures
            print_shop(seed, shut)
            failures += shut
    introduced = check_introductions(library)
    print_introduced(introduced)
    failures += introduced
    steered: list[Run] = []
    for branch in (*check_branches(library, jobs=jobs), *check_term_bands(library, world, jobs=jobs)):
        print_branch(branch)
        failures += branch.failures
        steered.append(branch.run)
    paced, pace = pace_failures(library, jobs=jobs)
    for run in paced:
        print_pace(run)
        print_nights(run)
        print_slept(run)
        print_cobb_again(run, world)
    failures += named_pace_failures(world, paced, pace, absent)
    density = measure_density(library, jobs)
    dense = density_failures(density, load_floor(), {p.name for p in load_policies()})
    print_marks(density, dense)
    failures += dense
    for named in check_names(library, jobs=jobs):
        print_named(named)
        failures += named.failures
        steered.append(named.run)
    said = said_by([*steered, *paced, *rolled] if seeds > 0 else [*steered, *paced])
    unreached = check_reached(world, steered) + check_feast_lines(world, [*steered, *paced]) + check_news_lines(world, said, sweep="seeds" if seeds > 0 else "pr")
    print_reached(world, len(steered), unreached)
    failures += unreached if absent is None else []
    failures += check_held_lines(world, said)
    if absent is not None:
        absent += unreached
    asked, wrong = check_asked(world, steered)
    print_asked(asked, wrong)
    failures += wrong
    unwritten = check_history(world, paced)
    print_history(len(shown_entries(world)), len(paced), unwritten)
    (failures if absent is None else absent).extend(unwritten)
    climbed = check_assessor(library, jobs)
    print_held(climbed.branches, climbed.failures)
    failures += climbed.failures
    print_not_checked()
    return failures


def reach(library: Library, seeds: int, jobs: int = 1, summary: Path | None = None) -> list[Failure]:
    """Each working's size plan against what is built (`content/ceilings/`), then how often each player policy's runs
    reach each ending (`policies/`), printed, never a failure against a target; the failures are the invariants its runs broke, each
    acceptance's fork among them (`guarantee/`), each aimed row
    reaching less than its floor (`policies/reach_floor.py`) and each common scene of the close that no run showed
    (`scenes/judged_closes.py`). With `summary` given, the shard's own runs are only a share of the sweep, so it writes its counts
    for `tools/check_reach_summaries.py` to judge over every shard, and fails only on its own runs' invariants."""
    world, failures = library.world(), list[Failure]()
    print_sizes(spread(shipped(), built(library.content, library.cases, library.callings, library.threadings,
                                        library.unthreadings, library.forgettings)))
    print_measured_sample()
    found = measure(library, seeds, jobs=jobs)
    print_answers(library, world, reduce(Taken.__or__, (m.taken for m in found), Taken()))
    for measured in found:
        print_reach(measured, world)
        failures += measured.failures
    said = reduce(Taken.__or__, (m.taken for m in found), Taken()).said
    closes = shown(c for m in found for c in m.closes)
    if summary is not None:
        write_reach_summary(summary, active(), seeds, aimed_counts(found), said, closes, exempt_counts(found))
        return failures
    return failures + judge(world, seeds, aimed_counts(found), said, closes, exempt_counts(found))


def aims(library: Library, seeds: int, jobs: int = 1, summary: Path | None = None) -> list[Failure]:
    """Each aimed row's runs, played without the invariant checks `reach` plays them with, for their floors alone
    (`policies/reach_floor.py`). With `summary` given it writes its shard's counts, for `tools/check_reach_summaries.py` to judge
    over every shard."""
    aimed = frozenset(p.name for p in load_policies() if p.aims_at is not None)
    found = measure(library, seeds, only=aimed, jobs=jobs, checked=False)
    failures = [f for m in found for f in m.failures]
    for failure in failures:
        print_failure(failure)
    if summary is not None:
        write_reach_summary(summary, active(), seeds, aimed_counts(found), frozenset(), {})
        return failures
    return failures + judge(library.world(), seeds, aimed_counts(found), frozenset(), {})


def imperfect(library: Library, seeds: int, jobs: int = 1) -> list[Failure]:
    """The imperfect players' runs, seeds 1..N each, played for their acceptances' forks (`guarantee/`), printing each
    run and its failures."""
    failures = list[Failure]()
    for run in imperfect_runs(library, seeds, target_day(library), jobs):
        print_guaranteed(run)
        failures += run.failures
    return failures


def refusing(library: Library, seeds: int) -> list[Failure]:
    """The refuse-everything player's runs, seeds 1..N each (`refusing.py`), printing each run's echo numbers and failures."""
    found = list[Failure]()
    for seed in range(1, seeds + 1):
        run, echoes = refuse_everything(library, seed, target_day(library))
        print_refusing(run, echoes)
        found += refusing_failures(run, echoes)
    return found


def endings(library: Library, jobs: int, absent: list[Failure] | None = None) -> list[Failure]:
    """Every scene that waits on an ending, steered to it (`scenes/endings.py`), printing each and every failure; a sharded
    sweep plays the scenes its shard owns."""
    scenes = check_ending_scenes(library, jobs, absent=absent)
    print_held(scenes.branches, scenes.failures)
    return list(scenes.failures)


def floor(library: Library, jobs: int = 1) -> list[Failure]:
    """The route floor (`branches/floor.py`), printing each target and visit let go, then what Cobb's notice taking
    each rare item closes (`branches/takings/check.py`), then every failure."""
    checked = check_floor(library, only=shard_targets(library.world()), jobs=jobs)
    for f in checked.floors:
        print_floor(f)
    print_squeeze(checked.runs, checked.squeezed)
    items = shard_items(library.world())
    takings = check_takings(library, items, jobs=jobs) if items else ()
    for taking in takings:
        print_taking(taking)
    failures = [*checked.failures, *(f for t in takings for f in t.failures)]
    for failure in failures:
        print_failure(failure)
    return failures


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m gotobeds_app.sim")
    parser.add_argument("--seeds", type=int, default=3, help="seeds 1..N, each played by every player")
    parser.add_argument("--days", type=int, default=None, help="play until this day (default: past the last played day)")
    parser.add_argument("--floor", action="store_true", help="run only the route floor (the nightly runs it on its own)")
    parser.add_argument("--reach", action="store_true",
                        help="run only the player policies' reach readout, seeds 1..N each (the nightly runs it on its own)")
    parser.add_argument("--aims", action="store_true",
                        help="run only the aimed policies' rows, unchecked, seeds 1..N each, for their reach floors (the nightly runs it on its own)")
    parser.add_argument("--endings", action="store_true",
                        help="run only the scenes that wait on an ending, each steered to it (the nightly runs it on its own)")
    parser.add_argument("--imperfect", action="store_true",
                        help="run only the imperfect players, seeds 1..N each, for their acceptances' forks (the nightly runs it on its own)")
    parser.add_argument("--refusing", action="store_true",
                        help="run only the player who refuses every pool customer, seeds 1..N, for the echoes' rules (a named one-off, in no sweep)")
    parser.add_argument("--shard", default="1/1", metavar="I/N",
                        help="play shard I of N of the steered runs: the N jobs together play each once (`sweep/shard.py`)")
    parser.add_argument("--slice", type=Path, default=None, metavar="FILE",
                        help="play a pull request's slice of the steered runs, given what it touched (`sweep/slice.py`)")
    parser.add_argument("--summary", type=Path, default=None, metavar="FILE",
                        help="write what this shard played and did not reach, for `tools/check_sweep_summaries.py` (required with a sharded sweep)")
    parser.add_argument("--jobs", type=int, default=1,
                        help="processes the seeded, branch, floor and reach runs are played across (CI passes its runner's cores)")
    args = parser.parse_args(argv)
    shard = parse(args.shard)
    if shard.count > 1 and args.summary is None:
        parser.error("a sharded run needs --summary")
    use(shard)
    picked = None if args.slice is None else Slice(read_touched(args.slice), FLOOR_CAP if args.floor else SWEEP_CAP)
    sliced(None if picked is None else picked.keep)
    logs.setup()
    library = load_content()
    absent: list[Failure] | None = [] if args.summary is not None or picked is not None else None
    failures = floor(library, args.jobs) if args.floor else reach(library, args.seeds, args.jobs, args.summary) if args.reach else \
        aims(library, args.seeds, args.jobs, args.summary) if args.aims else \
        endings(library, args.jobs, absent) if args.endings else imperfect(library, args.seeds, args.jobs) if args.imperfect else \
        refusing(library, args.seeds) if args.refusing else \
        simulate(library, args.seeds, args.days, args.jobs, absent)
    if args.summary is not None and not args.reach and not args.aims:
        write_summary(args.summary, shard, absent or [] if picked is None else [])
    if picked is not None:
        for left, runs in sorted(picked.left.items()):
            logs.info(LOG, "sim.slice_left", kind=left, runs=runs, checked="nightly")
        logs.info(LOG, "sim.slice", played=picked.kept, runs=picked.met, touched=picked.added, left=picked.left.total(),
                  unjudged=len(absent or []))
    logs.emit(LOG, logging.INFO if not failures else logging.ERROR, "sim.done", seeds=0 if args.floor or args.endings else args.seeds,
              shard=args.shard, floor=args.floor, reach=args.reach, aims=args.aims, endings=args.endings, imperfect=args.imperfect, refusing=args.refusing,
              violations=len(failures))
    return 1 if failures else 0
