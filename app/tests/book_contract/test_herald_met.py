"""An ending's herald is spoken by people already met (`sim/showings.py`, `herald_unmet`): it passes once they are met
and fails on a planted state where they are not."""
from dataclasses import replace

from gotobeds_app.engine import new_game
from gotobeds_app.services import shipped
from gotobeds_app.sim.showings import herald_unmet
from gotobeds_app.sim.violation import HERALD_UNMET

WORLD = shipped().world()
START = replace(new_game(1, WORLD), day=284)


def test_every_herald_names_its_ending_and_has_its_speakers() -> None:
    passed = WORLD.content.days_passed
    assert passed is not None and len(passed.passages) == 8
    for p in passed.passages:
        cast = WORLD.content.scene_by_id[p.herald].cast
        everyone = replace(START, met=tuple(sorted(cast)))
        assert herald_unmet(everyone, WORLD, p.herald) == [], p.herald
        found = herald_unmet(replace(START, met=()), WORLD, p.herald)
        assert [v.invariant for v in found] == [HERALD_UNMET] * len(cast), p.herald
