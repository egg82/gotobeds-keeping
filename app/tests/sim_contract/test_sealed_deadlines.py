"""The simulator's deadline check meets the Assessor's seal (`sim/deadlines.py`): work the seal shuts out is the
player's doing, but night work taken on with every night before its due day sealed fails the run. The world is the
shipped one with keepings recorded on the first four weeks' nights, so Thursday 32's visit seals nights 32 to 36."""
from dataclasses import replace

from gotobeds_app import engine
from gotobeds_app.content import load_content
from gotobeds_app.sim.deadlines import check_deadlines
from gotobeds_app.sim.violation import SEALED_WORK_TAKEN

WORLD = load_content().world()
SEALED = engine.State(seed=1, day=32, slot=engine.Slot.MORNING, hours_left=4, turn=0,
                      workings=tuple((d, "keeping") for d in (2, 8, 15, 22)))


def test_night_work_taken_with_every_night_sealed_fails_the_run() -> None:
    taken = replace(SEALED, ledger=(engine.Open("wat_kit_renewal", 35, works="kit", outcome="wat_renew"),))
    assert [v.invariant for v in check_deadlines(SEALED, taken, WORLD)] == [SEALED_WORK_TAKEN]
    later = replace(taken, ledger=(engine.Open("wat_kit_renewal", 38, works="kit", outcome="wat_renew"),))
    assert check_deadlines(SEALED, later, WORLD) == [], "Tuesday's night is open again"


def test_a_visit_the_seal_shuts_out_is_the_players_doing() -> None:
    opened = replace(SEALED, ledger=(engine.Open("wat_kit_renewal", 35),))
    assert check_deadlines(SEALED, opened, WORLD) == []
