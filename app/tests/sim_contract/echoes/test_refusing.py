"""The refuse-everything check (`gotobeds_app/sim/guarantee/refusing.py`) reads a run's shown pool echoes against the pool's rules:
the run is clean, and the check goes red on a planted second echo in a day and a repeated echo."""

from dataclasses import replace

from gotobeds_app.engine.counter.lapsing.pool_echo import pool_scenes
from gotobeds_app.sim.guarantee.refusing import read, refuse_everything
from tests.sim_contract.lib import library

SHORT = 60
"""Days the test plays: the first echoes show well before it."""


def _run():
    return refuse_everything(library(), 1, SHORT)[0]


def test_refusing_everything_shows_echoes_within_the_rules():
    _, echoes = refuse_everything(library(), 1, SHORT)
    assert echoes.shown > 0 and echoes.problems == () and echoes.repeated == 0 and echoes.most_in_a_day == 1


def _planted(*extra: tuple[str, int]):
    run = _run()
    return replace(run, state=replace(run.state, pool_echoes=(*run.state.pool_echoes, *extra)))


def test_a_second_echo_in_one_day_is_caught():
    run = _run()
    shown = {s for s, _ in run.state.pool_echoes}
    other = next(s for s in pool_scenes(library().world()) if s not in shown)
    day = run.state.pool_echoes[0][1]
    found = read(_planted((other, day)), library().world(), 0)
    assert any("pool echoes shown" in p for p in found.problems)


def test_a_repeated_echo_is_caught():
    run = _run()
    found = read(_planted(run.state.pool_echoes[0]), library().world(), 0)
    assert found.repeated > 0 and any("shown 2 times" in p for p in found.problems)


def test_a_second_echo_of_one_kind_in_a_season_is_caught():
    run = _run()
    scenes = pool_scenes(library().world())
    scene, day = run.state.pool_echoes[0]
    who, results = scenes[scene]
    shown = {s for s, _ in run.state.pool_echoes}
    other = next(s for s, (w, r) in scenes.items() if w == who and r == results and s not in shown)
    found = read(_planted((other, day + 1)), library().world(), 0)
    assert any("in the season from day" in p for p in found.problems)
