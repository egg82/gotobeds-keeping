"""The news-line check (`sim/branches/news/lines.py`) goes red on a thread or marsh line no run says unless it is held,
and on a held line that a run says or that is no thread or marsh line; a line held for one sweep is answered for only on
that sweep; the shipped ledger holds each line under an issue and a reason."""

from dataclasses import replace

from gotobeds_app.engine import News, When, World
from gotobeds_app.sim import Run, play
from gotobeds_app.sim.branches.news.lines import HELD_TAGS, Held, Sweep, check_held_lines, check_news_lines, load_held, said_by
from tests.sim_contract.lib import library

PLANTED = "planted_thread_line"


def _with_planted_line() -> tuple[World, Run]:
    """The shipped world with a thread line on Josiah that no `when` lets anyone hear, and a run that says nothing."""
    lib = library()
    villagers = tuple(replace(p, news=(*p.news, News(PLANTED, When(beat="josiah_fog_cough", states=("planted_state",)), "thread")))
                      if p.id == "josiah" else p for p in lib.content.villagers)
    world = replace(lib, content=replace(lib.content, villagers=villagers)).world()
    return world, play(lib, 1, "diligent", 2, checked=False)


def _details(world: World, runs: tuple[Run, ...], held: dict[str, Held], sweep: Sweep = "pr") -> list[str]:
    return [f.violation.detail for f in check_news_lines(world, said_by(runs), held, sweep)]


def _stale(world: World, runs: tuple[Run, ...], held: dict[str, Held]) -> list[str]:
    return [f.violation.detail for f in check_held_lines(world, said_by(runs), held)]


def test_a_planted_thread_line_no_run_says_goes_red_until_it_is_held_and_a_said_one_stays_quiet():
    world, run = _with_planted_line()
    lines = {n.line for p in world.content.villagers for n in p.news if n.tag in HELD_TAGS}
    assert PLANTED in lines and len(lines) > 100, "the check would pass on nothing"
    unheld = _details(world, (run,), {})
    assert f"{PLANTED}, josiah's thread or marsh line, was said in no run and is not held in news/held.json" in unheld
    assert len(unheld) == len(lines)
    assert _details(world, (run,), {line: Held(892, "planted") for line in lines}) == []
    said = replace(run, state=replace(run.state, said=(("somewhere", PLANTED, 10),)))
    assert PLANTED not in " ".join(_details(world, (said,), {}))


def test_a_held_line_a_run_says_or_that_is_not_a_thread_or_marsh_line_is_stale():
    world, run = _with_planted_line()
    lines = {n.line for p in world.content.villagers for n in p.news if n.tag in HELD_TAGS}
    everything = {line: Held(892, "planted") for line in lines}
    said = replace(run, state=replace(run.state, said=(("somewhere", PLANTED, 10),)))
    assert _stale(world, (said,), everything) == [f"{PLANTED} is held under #892 and was said in a run: take it off news/held.json"]
    assert _stale(world, (run,), {**everything, "wilf_news_shrove_pancakes": Held(892, "a feast line")}) == [
        "wilf_news_shrove_pancakes is held in news/held.json and is no thread or marsh line"]


def test_every_held_line_has_an_issue_and_a_reason_and_is_a_line_of_the_shipped_content():
    held = load_held()
    world = library().world()
    lines = {n.line for p in world.content.villagers for n in p.news if n.tag in HELD_TAGS}
    assert set(held) <= lines
    assert all(h.issue > 0 and h.reason.strip() and h.sweep in (None, "seeds", "reach") for h in held.values())


def test_a_line_held_for_one_sweep_is_answered_for_on_that_sweep_only():
    world, run = _with_planted_line()
    lines = {n.line for p in world.content.villagers for n in p.news if n.tag in HELD_TAGS}
    others = {line: Held(892, "planted") for line in lines - {PLANTED}}
    for sweep in ("seeds", "reach"):
        held = {**others, PLANTED: Held(910, "said on the nightly", sweep)}
        said = replace(run, state=replace(run.state, said=(("somewhere", PLANTED, 10),)))
        miss = f"{PLANTED} is held in news/held.json as said on the {sweep} sweep, and no run of it said it"
        assert _details(world, (run,), held, sweep) == [miss]
        assert _details(world, (said,), held, sweep) == []
        assert _stale(world, (said,), held) == [], "said on its sweep is what the hold is for, not stale"
    pr = {**others, PLANTED: Held(910, "said on the nightly", "reach")}
    assert _details(world, (run,), pr, "pr") == [] and _details(world, (run,), pr, "seeds") == []
    assert _details(world, (run,), {**others, PLANTED: Held(910, "x", "seeds")}, "pr") == []


def test_a_planted_line_no_sweep_says_goes_red_on_the_pr_and_seeded_sweeps_and_reach_answers_only_for_its_own():
    world, run = _with_planted_line()
    unheld = f"{PLANTED}, josiah's thread or marsh line, was said in no run and is not held in news/held.json"
    assert unheld in _details(world, (run,), {}, "pr") and unheld in _details(world, (run,), {}, "seeds")
    assert _details(world, (run,), {}, "reach") == []
    held = {PLANTED: Held(910, "planted", "reach")}
    assert len(_details(world, (run,), held, "reach")) == 1
