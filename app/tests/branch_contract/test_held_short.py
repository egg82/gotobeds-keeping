"""A `when` naming a visit `unmet` whose own `when` is on trust alone is steered by holding that trust short on the
visit's day (`trust.short_aims`): Wat's day-149 offer stands unmet for a player who never brought him close, and the
unasked-Moss echo waits on it so."""
from gotobeds_app.engine import when_of
from gotobeds_app.sim.branches import check
from gotobeds_app.sim.branches.trust import short_aims
from tests.sim_contract.lib import library

ECHO = "echo_hob_moss_unasked"


def test_a_visit_on_trust_alone_is_held_short_and_one_on_a_beat_is_not():
    world = library().world()
    when = when_of(world, ECHO)
    assert when is not None
    on = {c.beat: c for c in when.conditions}
    assert short_aims(world, "wat_teaches_calling")
    assert check._unmet_first(world, ECHO, on["wat_teaches_calling"], "unmet")
    assert not check._unmet_first(world, ECHO, on["hob_moss"], "unmet"), "control: Moss's ask waits on Wat's offer, not on trust"
    assert not check._unmet_first(world, ECHO, on["wat_teaches_calling"], "declined"), "control: only unmet is held short"
