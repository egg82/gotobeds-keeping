"""An ask left unanswered is echoed like one turned down (#1093): Hob's Moss and his forgetting, and Ivy's forgetting,
each get a scene on the day their declined echo stands; and where Hob was never brought to ask about Moss, he tells the
shop she is gone before any harvest line speaks of her. Each run plays the shipped content with the steered simulator
player."""
from dataclasses import replace
from functools import cache

from gotobeds_app.engine.passing.beat_state import holds
from gotobeds_app.services import shipped
from gotobeds_app.sim import play
from gotobeds_app.sim.branches.steer import Aim, steered
from gotobeds_app.sim.run import Run

LIB = shipped()
WORLD = LIB.world()
CALLED = (("wat_teaches_calling", "browband_called"),)


@cache
def run(aims: tuple[Aim, ...], day: int, walks: bool = True) -> Run:
    """`walks` false: the player never takes the working that spends the keeper's last years, so the year runs on."""
    return play(LIB, 1, "steered", day, using=steered(aims, walks=walks), checked=False)


def seen(done: Run) -> dict[str, str]:
    return {b: r for b, r in done.state.results if r == "seen"}


def test_moss_left_unanswered_is_echoed_on_day_177() -> None:
    done = run((*CALLED, ("hob_moss", "left")), 178)
    assert done.failures == () and dict(done.state.results)["hob_moss"] == "left"
    assert "echo_hob_moss_left" in seen(done) and "echo_hob_moss" not in seen(done)


def test_where_hob_was_never_asked_about_moss_he_says_she_is_gone_on_day_177() -> None:
    done = run((("wat_teaches_calling", "declined"),), 178)
    assert done.failures == () and "hob_moss" not in dict(done.state.results)
    assert "echo_hob_moss_unasked" in seen(done) and "echo_hob_moss_left" not in seen(done)
    gate = next(n for p in WORLD.content.villagers if p.id == "hob" for n in p.news if n.line == "hob_news_drove_gate")
    harvest = next(d for d in range(178, 300) if WORLD.calendar.facts(d).season == "harvest")
    assert holds(replace(done.state, day=harvest), WORLD, gate.when), "the drove-gate news follows on this route too"


def test_ivys_forgetting_left_unanswered_is_echoed_on_day_149() -> None:
    done = run((("lettice_forget", "brother_burnt"), ("ivy_forget", "left")), 150)
    assert done.failures == () and dict(done.state.results)["ivy_forget"] == "left"
    assert "echo_ivy_forget_left" in seen(done) and "echo_ivy_forget" not in seen(done)


def test_hobs_forgetting_left_unanswered_is_echoed_on_day_275() -> None:
    done = run((*CALLED, ("hob_moss", "moss_called"), ("lettice_forget", "brother_burnt"), ("hob_forget", "left")), 276, walks=False)
    assert done.failures == () and dict(done.state.results)["hob_forget"] == "left"
    assert "echo_hob_forget_left" in seen(done) and "echo_hob_forget" not in seen(done)
