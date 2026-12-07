"""The years price, read the way the page shows it (`takes_last_years`): a player who reads it turns down an offer whose
pick owes a keeping or calling back, and leaves a working to lapse, when that working would take the last years and
walk the shopkeeper into the marsh at dawn. A threading whose ring holds its side effect is read at its side price."""

from gotobeds_app.engine import (SIDE_YEARS, CallBack, Choose, Command, Decline, EndSlot, Refused, Renew, State, Thread, World,
                                 night_work, takes_last_years)


def _pays_years(world: World, command: Command) -> bool:
    if isinstance(command, Thread | Renew | CallBack):
        return True
    if not isinstance(command, Choose):
        return False
    visit = world.content.visit_by_id.get(command.visit)
    reply = None if visit is None else visit.on_outcome.get(command.pick)
    return reply is not None and (reply.works is not None or reply.calls is not None)


def _more(state: State, world: World, command: Command) -> int:
    """`SIDE_YEARS` for a `Thread` whose ring holds its side effect, the price its board shows; 0 otherwise."""
    work = next((w for w in night_work(state, world) if isinstance(command, Thread) and w.visit == command.visit), None)
    if work is None or not isinstance(command, Thread):
        return 0
    keeping = world.keepings[work.threading]
    try:
        return SIDE_YEARS if keeping.tie(command.charms) in keeping.costs_more else 0
    except Refused:
        return 0


def heeding_price(state: State, world: World, command: Command) -> Command:
    """`command`, unless it pays the last years: then the offer turned down, or the slot ended so the working lapses."""
    if not (_pays_years(world, command) and takes_last_years(state, world, _more(state, world, command))):
        return command
    return Decline(command.visit) if isinstance(command, Choose) else EndSlot()
