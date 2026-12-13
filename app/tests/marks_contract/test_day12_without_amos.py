"""Day 12's echo pair marks the week of days 8 to 14 by rule, not by the draw (design spec on #1080): with every Amos entry
taken out of the customer pool, so no Amos comes to the counter that morning, the morning still opens on one of its
halves, and a run whose only mark that week is that half leaves the week marked."""
from dataclasses import replace

from gotobeds_app.engine import EndSlot, Slot, World, apply, new_game, preview_end_slot
from gotobeds_app.services import shipped
from gotobeds_app.sim.readout import Readout
from gotobeds_app.sim.story.echo_weeks import check_echo_weeks
from gotobeds_app.sim.violation import ECHO_WEEK_UNMARKED

PAIR = 12
HANDED = (("amos_hands_chilblains", "gave_comfrey"), ("ivy_hands_chilblains", "left"))


def _ahead(world: World) -> list[str]:
    night = replace(new_game(1, world), day=PAIR - 1, slot=Slot.NIGHT, results=HANDED)
    morning = apply(night, EndSlot(), world)
    return [a.beat for a in preview_end_slot(morning, world).ahead]


def test_with_no_amos_in_the_draw_day_12_opens_on_its_half_and_the_week_is_marked() -> None:
    lib = shipped()
    world = lib.world()
    pool = world.content.customers
    assert pool is not None
    amos = {v.id for v in world.content.visits if v.villager == "amos"}
    planted = replace(world, content=replace(world.content, customers=replace(pool, pool=tuple(
        c for c in pool.pool if c.visit not in amos))))
    assert amos & set(_ahead(world)[1:]), "the control: seed 1 draws Amos to the counter on day 12"
    ahead = _ahead(planted)
    assert ahead[0] == "echo_break_12a" and len(ahead) > 1 and not amos & set(ahead)
    readout = Readout()
    readout.played_days.add(PAIR)
    after = replace(new_game(1, world), day=PAIR + 1)
    assert [v.invariant for v in check_echo_weeks(lib, readout, after)] == [ECHO_WEEK_UNMARKED]
    readout.first_came[ahead[0]] = PAIR
    assert check_echo_weeks(lib, readout, after) == []
