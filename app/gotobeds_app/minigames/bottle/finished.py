"""What each layer of a finished bottle makes, in the reading's own terms: the line a derived walk gives as the step's
why (`solver.walk`): its running result up to that layer, as the Rules panel shows it. A layer that makes nothing has no line."""
from .model import Case, Plan
from .rules import reading


def _names(case: Case, ids: tuple[str, ...]) -> str:
    names = [case.subject(s).name for s in ids]
    return " and ".join(names) if len(names) < 3 else f"{', '.join(names[:-1])} and {names[-1]}"


def finished(case: Case, layers: tuple[str, ...], everyday: bool) -> dict[str, str]:
    """For each layer of the full bottle `layers` (bottom first) that makes something, what it makes once the bottle is done:
    a call for a bottle at a calling, what it catches for an everyday one."""
    read = reading(case, Plan(layers))
    out: dict[str, str] = {}
    for item_id, call in zip(layers, read.calls):
        name = case.item(item_id).name
        mood = "gentle" if call is not None and call.gentle else "angry"
        if call is None:
            continue
        if call.who:
            out[item_id] = f"{name}: the bottle {'catches' if everyday else 'calls'} {_names(case, call.who)}, {mood}."
        elif call.far:
            out[item_id] = f"{name}: the way into the fen is open."
    return out
