"""The years price, read the way the page shows it (`takes_last_years`): a player who reads it turns down an offer whose
pick owes a keeping or calling back, and leaves a working to lapse, when that working would take the last years and
walk the shopkeeper into the marsh at dawn."""

from gotobeds_app.engine import CallBack, Choose, Command, Decline, EndSlot, Renew, State, Thread, World, takes_last_years


def _pays_years(world: World, command: Command) -> bool:
    if isinstance(command, Thread | Renew | CallBack):
        return True
    if not isinstance(command, Choose):
        return False
    visit = world.content.visit_by_id.get(command.visit)
    reply = None if visit is None else visit.on_outcome.get(command.pick)
    return reply is not None and (reply.works is not None or reply.calls is not None)


def heeding_price(state: State, world: World, command: Command) -> Command:
    """`command`, unless it pays the last years: then the offer turned down, or the slot ended so the working lapses."""
    if not (takes_last_years(state, world) and _pays_years(world, command)):
        return command
    return Decline(command.visit) if isinstance(command, Choose) else EndSlot()
