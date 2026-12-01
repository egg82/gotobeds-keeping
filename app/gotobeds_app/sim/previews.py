"""The previews come true: the state after a committed wait or end of slot is the one the preview described."""

from gotobeds_app.engine import SLOT_HOURS, EndSlotPreview, Open, Slot, State, WaitPreview, World

from .violation import END_SLOT_PREVIEW, WAIT_PREVIEW, Violation


def _entered(before: State, after: State, world: World, day: int, slot: Slot, invariant: str) -> list[Violation]:
    hours = 0 if world.calendar.is_closed(day, slot) else SLOT_HOURS[slot]
    found = [
        ("day", after.day, day), ("slot", after.slot, slot), ("hours_left", after.hours_left, hours),
        ("beat", after.beat, 0), ("turn", after.turn, before.turn + 1),
    ]
    return [Violation(invariant, f"{name} is {got} after the commit, the preview said {want}")
            for name, got, want in found if got != want]


def _lapsed(before: State, after: State) -> list[str]:
    return [beat for beat, result in after.results[len(before.results):] if result == "none"]


def check_wait(before: State, after: State, preview: WaitPreview, world: World) -> list[Violation]:
    """`after` is what `preview` said `WaitFor` would do from `before`: the arrival morning entered, and exactly the
    commissions the preview said fall due have lapsed and left the ledger."""
    found = _entered(before, after, world, preview.arrives.day, Slot.MORNING, WAIT_PREVIEW)
    due = sorted(d.ref for d in preview.due if d.kind == "commission")
    if sorted(_lapsed(before, after)) != due:
        found.append(Violation(WAIT_PREVIEW, f"{len(due)} previewed to fall due {due}, lapsed {sorted(_lapsed(before, after))}"))
    if any(o.due < after.day for o in after.ledger):
        found.append(Violation(WAIT_PREVIEW, "a commission past its day is still on the ledger"))
    return found


def _expected_results(preview: EndSlotPreview) -> list[tuple[str, str]]:
    return [(a.beat, "seen" if a.effect == "unseen" else "left") for a in preview.ahead if a.effect != "commission"]


def check_end_slot(before: State, after: State, preview: EndSlotPreview, world: World) -> list[Violation]:
    """`after` is what `preview` said `EndSlot` would do: the next slot entered, each beat let go as its `effect` says,
    and exactly the commissions of `lapses` gone."""
    found = _entered(before, after, world, preview.arrives.day, preview.next_slot, END_SLOT_PREVIEW)
    if preview.hours_unspent != before.hours_left:
        found.append(Violation(END_SLOT_PREVIEW, f"{preview.hours_unspent} hours previewed unspent of {before.hours_left}"))
    new = after.results[len(before.results):]
    if [r for r in new if r[1] != "none"] != _expected_results(preview):
        found.append(Violation(END_SLOT_PREVIEW, "the beats let go are not the previewed ones, in order"))
    if [b for b, r in new if r == "none"] != [d.ref for d in preview.lapses]:
        found.append(Violation(END_SLOT_PREVIEW, f"{len(preview.lapses)} commissions previewed to lapse, others did"))
    opened = [Open(a.beat, a.due) for a in preview.ahead if a.effect == "commission" and a.due is not None]
    gone = {d.ref for d in preview.lapses}
    want = tuple(o for o in (*before.ledger, *opened) if o.visit not in gone)
    if after.ledger != want:
        found.append(Violation(END_SLOT_PREVIEW, "the ledger is not the previewed one"))
    return found
