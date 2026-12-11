"""The news-line check (`sim/branches/news/lines.py`) goes red on a thread or marsh line no run says unless it is held,
and on a held line that a run says or that is no thread or marsh line; the shipped ledger holds each line under an issue
and a reason."""

from dataclasses import replace

from gotobeds_app.engine import News, When, World
from gotobeds_app.sim import Run, play
from gotobeds_app.sim.branches.news.lines import HELD_TAGS, check_held_lines, check_news_lines, load_held
from tests.sim_contract.lib import library

PLANTED = "planted_thread_line"


def _with_planted_line() -> tuple[World, Run]:
    """The shipped world with a thread line on Josiah that no `when` lets anyone hear, and a run that says nothing."""
    lib = library()
    villagers = tuple(replace(p, news=(*p.news, News(PLANTED, When(beat="josiah_fog_cough", states=("planted_state",)), "thread")))
                      if p.id == "josiah" else p for p in lib.content.villagers)
    world = replace(lib, content=replace(lib.content, villagers=villagers)).world()
    return world, play(lib, 1, "diligent", 2, checked=False)


def _details(world: World, runs: tuple[Run, ...], held: dict[str, tuple[int, str]]) -> list[str]:
    return [f.violation.detail for f in check_news_lines(world, runs, held)]


def _stale(world: World, runs: tuple[Run, ...], held: dict[str, tuple[int, str]]) -> list[str]:
    return [f.violation.detail for f in check_held_lines(world, runs, held)]


def test_a_planted_thread_line_no_run_says_goes_red_until_it_is_held_and_a_said_one_stays_quiet():
    world, run = _with_planted_line()
    lines = {n.line for p in world.content.villagers for n in p.news if n.tag in HELD_TAGS}
    assert PLANTED in lines and len(lines) > 100, "the check would pass on nothing"
    unheld = _details(world, (run,), {})
    assert f"{PLANTED}, josiah's thread or marsh line, was said in no run and is not held in news/held.json" in unheld
    assert len(unheld) == len(lines)
    assert _details(world, (run,), {line: (892, "planted") for line in lines}) == []
    said = replace(run, state=replace(run.state, said=(("somewhere", PLANTED, 10),)))
    assert PLANTED not in " ".join(_details(world, (said,), {}))


def test_a_held_line_a_run_says_or_that_is_not_a_thread_or_marsh_line_is_stale():
    world, run = _with_planted_line()
    lines = {n.line for p in world.content.villagers for n in p.news if n.tag in HELD_TAGS}
    everything = {line: (892, "planted") for line in lines}
    said = replace(run, state=replace(run.state, said=(("somewhere", PLANTED, 10),)))
    assert _stale(world, (said,), everything) == [f"{PLANTED} is held under #892 and was said in a run: take it off news/held.json"]
    assert _stale(world, (run,), {**everything, "wilf_news_shrove_pancakes": (892, "a feast line")}) == [
        "wilf_news_shrove_pancakes is held in news/held.json and is no thread or marsh line"]


def test_every_held_line_has_an_issue_and_a_reason_and_is_a_line_of_the_shipped_content():
    held = load_held()
    world = library().world()
    lines = {n.line for p in world.content.villagers for n in p.news if n.tag in HELD_TAGS}
    assert set(held) <= lines
    assert all(issue > 0 and reason.strip() for issue, reason in held.values())
