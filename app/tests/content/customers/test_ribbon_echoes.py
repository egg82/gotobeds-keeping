"""Lettice's black ribbon comes off the Five Bells' sign once: when she took it down herself (`echo_ribbon_down`), the
narration that it is gone (`echo_ribbon_gone`) does not also play, though both outcomes stand in one run."""
from gotobeds_app.engine.passing.beat_state import holds
from gotobeds_app.services import shipped
from tests.content.test_wat_later_visits import morning

LIB = shipped()
WORLD = LIB.world()
SCENES = {s.id: s for s in LIB.content.scenes}
BOTH = (("lettice_coat_held", "coat_ribbon"), ("lettice_forget", "brother_burnt"))
ONLY_FORGET = (("lettice_coat_held", "coat_held"), ("lettice_forget", "brother_burnt"))


def _plays(results: tuple[tuple[str, str], ...], scene: str) -> bool:
    return holds(morning(46, results=results), WORLD, SCENES[scene].when)


def test_when_both_outcomes_stand_only_the_ribbon_taken_down_plays() -> None:
    assert _plays(BOTH, "echo_ribbon_down") and not _plays(BOTH, "echo_ribbon_gone")


def test_the_forgetting_alone_still_plays_the_ribbon_gone() -> None:
    assert _plays(ONLY_FORGET, "echo_ribbon_gone") and not _plays(ONLY_FORGET, "echo_ribbon_down")
