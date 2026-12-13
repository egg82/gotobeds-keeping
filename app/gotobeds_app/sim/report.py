"""The simulator's printed output: logfmt lines through the app's one logging setup, ids and counts only."""

import logging

from .. import logs
from ..content import Library
from ..content.ceilings import Spread
from gotobeds_app.engine import Command, World, post_on, stands_at, to_wire, years_spent

from .branches import Branch, Floor, Named
from .branches.reached import carried
from .branches.takings.check import Taking
from .story.measured import MIN_N, SAMPLE_LIMIT
from .policies import Measured, Taken, unfound, unpicked
from .guarantee.pays import policy_rows, run_fields, settled_rows
from .readout import REPEAT_TARGET, RUN_HOURS
from .guarantee.refusing import Echoes
from .run import Failure, Run
from .story.close import tally
from .story.marks import Density
from .story.pace import counted
from .violation import CHECKED_NIGHTLY, NOT_CHECKED

LOG = logging.getLogger("gotobeds.sim")


def command_text(command: Command) -> str:
    kind, payload = to_wire(command)
    return " ".join([kind, *(f"{k}={v}" for k, v in payload.items())])


def print_not_checked() -> None:
    for invariant, reason in NOT_CHECKED.items():
        logs.info(LOG, "sim.not_checked", invariant=invariant, reason=reason)
    for invariant, where in CHECKED_NIGHTLY.items():
        logs.info(LOG, "sim.checked_nightly", invariant=invariant, checked=where)


def print_failure(failure: Failure) -> None:
    logs.error(LOG, "sim.violation", seed=failure.seed, player=failure.player, invariant=failure.violation.invariant,
               detail=failure.violation.detail, commands=len(failure.log))
    for i, command in enumerate(failure.log):
        logs.error(LOG, "sim.log", seed=failure.seed, player=failure.player, step=i, command=command_text(command))


def print_guaranteed(run: Run) -> None:
    """One imperfect player's run, played for its acceptances' forks (`guarantee/`)."""
    logs.info(LOG, "sim.guaranteed", seed=run.seed, player=run.player, final_day=run.state.day, commands=len(run.log),
              violations=len(run.failures))
    for failure in run.failures:
        print_failure(failure)


def print_refusing(run: Run, echoes: Echoes) -> None:
    """One refuse-everything run's echo numbers (`refusing.py`)."""
    logs.info(LOG, "sim.refusing", seed=run.seed, final_day=run.state.day, commands=len(run.log), shown=echoes.shown,
              most_in_a_day=echoes.most_in_a_day, most_per_season=echoes.most_per_season, repeated=echoes.repeated,
              held=echoes.held, dropped=echoes.dropped, violations=len(echoes.problems))


def print_branch(branch: Branch) -> None:
    logs.info(LOG, "sim.branch", beat=branch.beat, state=branch.state, came=branch.came, final_day=branch.run.state.day,
              commands=len(branch.run.log), violations=len(branch.failures))
    for failure in branch.failures:
        print_failure(failure)


def print_held(branches: tuple[Branch, ...], failures: tuple[Failure, ...]) -> None:
    """Each steered scene (`scenes/`), whether it came, then every failure: its runs' broken invariants, each scene that
    did not come and is not held, and each stale held line."""
    for b in branches:
        logs.info(LOG, "sim.scene", beat=b.beat, state=b.state, came=b.came, player=b.run.player,
                  final_day=b.run.state.day, commands=len(b.run.log), **({"part": part} if (part := getattr(b, "part", "")) else {}))
    for failure in failures:
        print_failure(failure)


def print_reached(world: World, runs: int, unreached: tuple[Failure, ...]) -> None:
    logs.info(LOG, "sim.reached", visits=len(world.content.visits), cases=sum(len(carried(v)) for v in world.content.visits),
              runs=runs, violations=len(unreached))
    for failure in unreached:
        print_failure(failure)


def print_history(entries: int, runs: int, unwritten: tuple[Failure, ...]) -> None:
    logs.info(LOG, "sim.history", entries=entries, runs=runs, violations=len(unwritten))
    for failure in unwritten:
        print_failure(failure)


def print_marks(found: list[Density], failures: list[Failure]) -> None:
    """Each policy's story weeks with no mark, against its floor (`story/marks.py`)."""
    for d in found:
        logs.info(LOG, "sim.marks", policy=d.policy, runs=d.runs, story_weeks=d.weeks, empty=d.empty, worst_run=d.worst)
    for failure in failures:
        print_failure(failure)


def print_asked(came: int, wrong: tuple[Failure, ...]) -> None:
    """The customers who came on a day asking for customers who ask wrong, across the steered runs (`check_asked`)."""
    logs.info(LOG, "sim.asked", customers=came, violations=len(wrong))
    for failure in wrong:
        print_failure(failure)


def print_named(named: Named) -> None:
    logs.info(LOG, "sim.name", entry=named.entry, state=named.state, written=named.written,
              final_day=named.run.state.day, violations=len(named.failures))
    for failure in named.failures:
        print_failure(failure)


def print_floor(floor: Floor) -> None:
    logs.info(LOG, "sim.floor", target=floor.target, let_go=floor.beat or "-", reached_by=floor.saved_by or "-",
              held=floor.held or "-", violations=len(floor.failures))


def print_shop(seed: int, failures: tuple[Failure, ...]) -> None:
    """The shut-door run of one seed (`branches/shop.py`): a violation for each way it did not reach The shop."""
    logs.info(LOG, "sim.shop", seed=seed, violations=len(failures))
    for failure in failures:
        print_failure(failure)


def print_introduced(failures: tuple[Failure, ...]) -> None:
    """The introducing run (`branches/introduced.py`): a violation for each thing needed before its step, or a state
    whose only ways forward are greyed."""
    logs.info(LOG, "sim.introduced", violations=len(failures))
    for failure in failures:
        print_failure(failure)


def print_reach_floor(seeds: int, floor_seeds: int, failures: list[Failure]) -> None:
    """Whether each aimed row's reach held its floor (`policies/reach_floor.py`); `checked=false` for a run of other seeds."""
    logs.info(LOG, "sim.reach_floor", seeds=seeds, floor_seeds=floor_seeds, checked=str(seeds == floor_seeds).lower(),
              violations=len(failures))
    for failure in failures:
        print_failure(failure)


def print_reach(measured: Measured, world: World) -> None:
    """One policy's reach per ending, against the target of the one it aims at; a readout, never a failure. Then how
    each ending it reached closed: runs per count of epilogue lines, and runs that reached the end card."""
    reach, policy = measured.reach, measured.policy
    for ending, (runs, counts, cards) in sorted(tally(measured.closes).items()):
        logs.info(LOG, "sim.close", policy=policy.name, aim=measured.aim or "-", ending=ending, runs=runs, cards=cards,
                  **{f"epilogue_{n}": k for n, k in sorted(counts.items())})
    for ending, target, share in reach.rows(world, measured.aim, policy.light):
        logs.info(LOG, "sim.reach", policy=policy.name, aim=measured.aim or "-", ending=ending,
                  target="-" if target is None else target, measured=share, runs=reach.runs)
    for row in policy_rows(reach.trades, world):
        logs.info(LOG, "sim.pays", policy=policy.name, aim=measured.aim or "-", **row)
    for row in settled_rows(reach.lapses):
        logs.info(LOG, "sim.pays_settled", policy=policy.name, aim=measured.aim or "-", **row)
    hours = reach.hours()
    if hours is not None:
        logs.info(LOG, "sim.hours", policy=policy.name, aim=measured.aim or "-", least=hours[0], mean=hours[1],
                  most=hours[2], customers=reach.customer_hours(), band=f"{RUN_HOURS[0]:g}-{RUN_HOURS[1]:g}", runs=reach.runs,
                  hours_model=hours[1], hours_measured=reach.measured_hours(), unpriced_kinds=reach.unpriced_kinds())
    for row in reach.customers():
        logs.info(LOG, "sim.customers_season", policy=policy.name, aim=measured.aim or "-", **row)
    for row in reach.pacing_rows():
        logs.info(LOG, "sim.hours_kind", policy=policy.name, aim=measured.aim or "-", **row)
    for failure in measured.failures:
        print_failure(failure)


def print_answers(library: Library, world: World, found: Taken) -> None:
    """Each offered answer no policy's run took, and each clue no run saw; a readout, never a failure."""
    left, dark = unpicked(library, world, found), unfound(world, found)
    logs.info(LOG, "sim.answers", visits=len(found.came), taken=len(found.picked), unpicked=len(left),
              clues_unfound=len(dark))
    for visit, answer in left:
        logs.info(LOG, "sim.unpicked", visit=visit, answer=answer)
    for shelf in dark:
        logs.info(LOG, "sim.unfound_clue", shelf=shelf)


def print_measured_sample() -> None:
    """The limit of the measured prices, once per `--reach` (`measured.py`)."""
    logs.info(LOG, "sim.measured_sample", min_n=MIN_N, limit=SAMPLE_LIMIT)


def print_sizes(spreads: list[Spread]) -> None:
    """Each working's size plan, planned against built (`content/ceilings/readout.py`); a readout, never a failure."""
    for s in spreads:
        logs.info(LOG, "sim.sizes", working=s.working, ceiling=s.ceiling, at_ceiling=s.at_ceiling, over=s.over,
                  unbuilt=s.unbuilt, sizes=",".join(f"{n}:{k}" for n, k in s.sizes) or "-")
        for case, settled, planned, made in s.rows:
            logs.info(LOG, "sim.size", working=s.working, case=case, start="-" if settled is None else ",".join(settled) or "none",
                      planned=planned, built="-" if made is None else made)


def print_repeats(run: Run, pools: dict[str, int]) -> None:
    """The vignettes' repeat readout: per season, the slots closed on a vignette, how many said a vignette the run had
    already said, that season or an earlier one, and the season's pool of ordinary vignettes. A readout, never a failure."""
    for season, (closed, repeats) in run.readout.repeats().items():
        logs.info(LOG, "sim.vignettes", seed=run.seed, player=run.player, season=season, closed=closed, repeats=repeats,
                  repeat_rate=round(repeats / closed, 2), plain_pool=pools.get(season, 0))


def print_pays(run: Run, world: World) -> None:
    """One run's lots and what paid each, and each designed squeeze as bound, paid around or never met
    (`guarantee/pays.py`). A readout, never a failure."""
    logs.info(LOG, "sim.pays_run", seed=run.seed, player=run.player, **run_fields(run.readout.trades, world))


def print_customers(run: Run, pools: dict[str, int]) -> None:
    """The ordinary customers' repeat readout, as the vignettes': per season, how many came, how many brought a
    villager-and-problem pair already seen that season, their share against `REPEAT_TARGET` and whether it is over,
    and the season's pool. A readout, never a failure."""
    for season, (came, repeats, share, over) in run.readout.customer_shares().items():
        logs.info(LOG, "sim.customers", seed=run.seed, player=run.player, season=season, came=came, repeats=repeats,
                  repeat_rate=round(share, 2), target=REPEAT_TARGET, over=over, pool=pools.get(season, 0))


def print_news(run: Run) -> None:
    """The ordinary customers' news readout (`story/said/news.py`): per season, the news lines said, the customers who said none
    and the lines said that the run had already said (0 while the once-a-save rule holds). A readout, never a failure."""
    for season, (said, silent, repeats) in run.readout.news.per_season().items():
        logs.info(LOG, "sim.news", seed=run.seed, player=run.player, season=season, said=said, silent=silent, repeats=repeats)


def print_pace(run: Run) -> None:
    logs.info(LOG, "sim.pace", seed=run.seed, player=run.player, ebba_post=post_on(run.state, run.state.day),
              workings=counted(run), final_day=run.state.day)


def _each(values: tuple[int | bool | None, ...]) -> str:
    return ",".join("-" if v is None else str(int(v)) for v in values)


def print_nights(run: Run) -> None:
    """Each named window's night work against its open nights (`story/nights.py`): per night the jobs open and whether
    the night is open (1 or 0, `-` never reached), the distinct jobs, those due inside it, the open nights, and the
    tightest run of nights inside it (`Count.tightest`, signed, with its days). A readout, never a failure."""
    for c in run.readout.nights.counts():
        more = "-" if c.more_work is None else str(c.more_work).lower()
        tight = "-" if c.tightest is None else f"{c.tightest[0]:+d}"
        tight_days = "-" if c.tightest is None else f"{c.tightest[1]}-{c.tightest[2]}"
        logs.info(LOG, "sim.night_window", seed=run.seed, player=run.player, window=c.window.id,
                  days=f"{c.window.first}-{c.window.last}", work=_each(c.work), open=_each(c.open), jobs=c.jobs,
                  due_inside=c.due, nights=c.nights, unreached=c.unreached, more_work_than_nights=more,
                  tightest=tight, tightest_days=tight_days)


def print_slept(run: Run) -> None:
    """The mornings the run slept through (`story/slept.py`): how many, and those on a day nobody plays, each as
    night:day. A readout, never a failure."""
    slept = run.readout.slept
    logs.info(LOG, "sim.slept_mornings", seed=run.seed, player=run.player, slept=slept.total, unplayed=len(slept.unplayed),
              nights=",".join(f"{s.night}:{s.day}" for s in slept.unplayed) or "-")


def print_cobb_again(run: Run, world: World) -> None:
    """How often the run's Cobb visits went past the end of a stage's again-list (`story/cobb/again.py`): per stage with a
    list, its showings and the ones past the end, which say the last again-scene again. A readout, never a failure."""
    law = world.content.assessor
    out = run.readout.cobb_again
    stages = [s.id for s in law.stages if s.again] if law is not None else []
    logs.info(LOG, "sim.cobb_again", seed=run.seed, player=run.player,
              **{f"{k}_{n}": getattr(out, n)[k] for k in stages for n in ("shown", "repeated")})


def print_taking(taking: Taking) -> None:
    """What Cobb's notice taking one rare item closes (`branches/takings/check.py`): a line for the item, then one per route
    it closes and one per target (a patron's way or an ending) with the routes that still reach it."""
    logs.info(LOG, "sim.taking", item=taking.item, written_by=len(taking.written_by), closed=len(taking.closed),
              blind=len(taking.blind), violations=len(taking.failures))
    for c in taking.closed:
        logs.info(LOG, "sim.taking.closed", item=taking.item, route=c.route, targets=",".join(c.targets) or "-",
                  aims=",".join(c.aims) or "-")
    for target, kept in taking.kept:
        logs.info(LOG, "sim.taking.kept", item=taking.item, target=target, kept=kept)


def print_squeeze(runs: int, squeezed: int) -> None:
    """How many of the floor's runs had a promise owing a remedy another promise held a unit of, with no move offered to it.
    Any is also a failure (`branches/floor.py`, `Checked.failures`); with none, it says so rather than faking one."""
    note = {} if squeezed else {"note": "no run had a squeeze with no move offered"}
    logs.info(LOG, "sim.squeeze", runs=runs, squeezed=squeezed, **note)


def _post(post: int | None) -> int | str:
    return "-" if post is None else post


def print_run(run: Run, world: World) -> None:
    out = run.readout
    for day in sorted(out.beats):
        logs.info(LOG, "sim.day", seed=run.seed, player=run.player, day=day, **{k: v for k, v in sorted(out.beats[day].items())})
    logs.info(LOG, "sim.run", seed=run.seed, player=run.player, target_day=run.target_day, final_day=run.state.day,
              commands=len(run.log), refused=run.refused, played_days=len(out.played_days), diagnoses=out.diagnoses,
              customers=out.customers, makes=out.makes, set_asides=out.set_asides, contested=out.contested, hand_overs=out.hand_overs, threadings=out.threadings, releasings=out.releasings,
              forgettings=out.forgettings,
              years=years_spent(run.state, world),
              lapsed=out.lapsed, let_go=sum(out.lapses.let_go.values()), exempt_book=out.exempt_book, missed_offered=out.misses.offered, missed_none_offered=out.misses.none_offered, carter_days=len(out.trades.carter_days), cart_trades=out.trades.bought, trades_per_carter_day=out.trades.per_day(),
              carter_days_traded=out.trades.share(), missed_in_seal=out.missed_in_seal, empty_nights=out.empty.most, assessor_level=out.assessor_level,
              minutes=out.minutes, customer_minutes=out.customer_minutes, ebba_post=_post(stands_at(run.state, world, run.state.day)),
              ebba_post_martinmas=_post(out.martinmas_post), ending=out.ending or "-", violations=len(run.failures), **{f"beats_{k}": v for k, v in sorted(out.total().items())})
    for failure in run.failures:
        print_failure(failure)
