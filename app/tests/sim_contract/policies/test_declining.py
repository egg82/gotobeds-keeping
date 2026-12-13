"""Turning a promise down with a reason (`players/declining.py`): the run logs the plain engine command and the readout
counts the reason by week and kind (`guarantee/lapses.py`); a steered policy that never walks declines at the counter a
night-work promise whose working would take the last years, in place of promising it and ending the slot."""

import random

from gotobeds_app.content import Library
from gotobeds_app.engine import Choose, Command, Decline, Next, Serve, State, World, apply, counter, guided_open, takes_last_years
from gotobeds_app.engine.state import replace as state_with
from gotobeds_app.sim import play
from gotobeds_app.sim.branches.steer import steered
from gotobeds_app.sim.branches.steering.years import within_years
from gotobeds_app.sim.guarantee.lapses import Lapses
from gotobeds_app.sim.guarantee.pays import declined_rows
from gotobeds_app.sim.players import PLAYERS
from gotobeds_app.sim.players.declining import Declined, PassedBy, Why, plain, promised_kind
from gotobeds_app.sim.run import steps
from tests.sim_contract.lib import library

LIB = library()
WORLD = LIB.world()
STEPS = [b for b, a in steps(play(LIB, 1, "diligent", 40, checked=False), WORLD) if a is not None]


def test_plain_gives_the_engine_command() -> None:
    assert type(plain(Declined("v", Why.CAPACITY, "owes"))) is Decline and plain(Declined("v", Why.CAPACITY, "owes")) == Decline("v")
    assert type(plain(PassedBy("v", Why.CAPACITY, "owes"))) is Next
    assert plain(Serve("v", "c", "r")) == Serve("v", "c", "r")


def _declining(state: State, library: Library, world: World, rng: random.Random) -> Command:
    command = PLAYERS["diligent"](state, library, world, rng)
    if isinstance(command, Serve) and counter(state, world) == command.visit and guided_open(state, world) is None:
        return Declined(command.visit, Why.CAPACITY, "owes")
    return command


def test_the_run_logs_the_plain_decline_and_the_readout_counts_its_reason() -> None:
    run = play(LIB, 1, "declining", 8, using=_declining, checked=False)
    declines = [c for c in run.log if isinstance(c, Decline)]
    assert declines and all(type(c) is Decline for c in declines)
    counted = run.readout.lapses.declined
    assert sum(counted.values()) == len(declines)
    assert {(why, kind) for why, _, kind in counted} == {(Why.CAPACITY, "owes")}
    assert {week for _, week, _ in counted} <= {1, 2}


def _night_ask() -> State:
    def night(beat: str | None) -> bool:
        visit = None if beat is None else WORLD.content.visit_by_id.get(beat)
        return visit is not None and visit.kind == "ask" and any(r.works or r.calls for r in visit.on_outcome.values())
    return next(b for b in STEPS if night(counter(b, WORLD)))


def _spent(state: State) -> State:
    """`state` with keepings paid until the next one takes the last years."""
    while not takes_last_years(state, WORLD):
        state = state_with(state, workings=(*state.workings, (state.day, "keeping")))
    return state


def test_a_policy_that_never_walks_declines_a_keeping_it_could_not_pay_for() -> None:
    fresh = _night_ask()
    beat = counter(fresh, WORLD)
    assert beat is not None
    chosen = steered((), walks=True)(fresh, LIB, WORLD, random.Random(1))
    assert isinstance(chosen, Choose | Serve) and chosen.visit == beat
    state = _spent(fresh)
    walks = steered((), walks=True)(state, LIB, WORLD, random.Random(1))
    assert isinstance(walks, Choose | Serve)
    kind = promised_kind(state, apply(state, walks, WORLD), beat)
    assert kind in ("works", "calls")
    assert within_years(steered((), walks=False))(state, LIB, WORLD, random.Random(1)) == Declined(beat, Why.YEARS, kind)
    assert within_years(steered((), walks=False))(fresh, LIB, WORLD, random.Random(1)) == chosen
    assert steered((), walks=False)(state, LIB, WORLD, random.Random(1)) == walks


def test_the_declined_rows_sum_each_reason_week_and_kind_over_the_runs() -> None:
    one, two = Lapses(), Lapses()
    one.declined["capacity", 3, "owes"] += 2
    two.declined["capacity", 3, "owes"] += 1
    two.declined["years", 9, "works"] += 1
    assert declined_rows([one, two]) == [
        {"why": "capacity", "week": 3, "kind": "owes", "runs": 2, "declined": 3},
        {"why": "years", "week": 9, "kind": "works", "runs": 2, "declined": 1}]
