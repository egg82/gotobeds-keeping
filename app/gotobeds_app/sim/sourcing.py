"""Sourcing comes true as shown: a `Source` is accepted exactly when `offers` listed it with no refusal (or only `held_for_promise`,
for one naming its payment), and an
accepted one spends the hours it showed, takes the remedy it showed and brings what it listed (cut by a cap as shown), at once or, for one that
arrives later, as coming on the day it showed (docs/decisions/principles.md, "Every shown number comes true")."""

from gotobeds_app.engine import Coming, Offer, Refused, Source, State, World, apply, offers

from .violation import SOURCE_SHOWN, Violation


def _moved(before: State, after: State, shown_takes: str | None, shown: Offer) -> list[str]:
    wrong: list[str] = []
    sourcing = shown.sourcing
    later = sourcing.arrives_in_days > 0
    for item, n in shown.brings:
        if after.held(item) - before.held(item) != (0 if later else n):
            wrong.append(f"{item} moved {after.held(item) - before.held(item)}, {0 if later else n} shown")
    coming = after.coming[len(before.coming):]
    if later and coming != (Coming(before.day + sourcing.arrives_in_days, sourcing.id),):
        wrong.append(f"coming {len(coming)}, not one on day {before.day + sourcing.arrives_in_days}")
    if shown_takes is not None and before.held(shown_takes) - after.held(shown_takes) != 1:
        wrong.append(f"{shown_takes} moved {after.held(shown_takes) - before.held(shown_takes)}, -1 shown")
    return wrong


def attempt_source(state: State, command: Source, world: World) -> tuple[State | None, list[Violation]]:
    shown = next((o for o in offers(state, world) if o.sourcing.id == command.sourcing), None)
    listed = shown is not None and (shown.refused is None or (shown.refused == "held_for_promise" and command.pays is not None))
    try:
        after = apply(state, command, world)
    except Refused as refused:
        if listed:
            return None, [Violation(SOURCE_SHOWN, f"{command.sourcing}: listed, refused as {refused.reason}")]
        if shown is not None and shown.refused != refused.reason:
            return None, [Violation(SOURCE_SHOWN, f"{command.sourcing}: listed {shown.refused}, refused as {refused.reason}")]
        return None, []
    if shown is None or not listed:
        return after, [Violation(SOURCE_SHOWN, f"{command.sourcing}: not listed as accepted, accepted")]
    found = [Violation(SOURCE_SHOWN, f"{command.sourcing}: {w}") for w in _moved(state, after, command.pays or shown.takes, shown)]
    spent = state.hours_left - after.hours_left
    if spent != shown.sourcing.hours:
        found.append(Violation(SOURCE_SHOWN, f"{command.sourcing}: {shown.sourcing.hours} hours shown, {spent} spent"))
    return after, found
