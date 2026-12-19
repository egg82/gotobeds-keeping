"""The previews come true: the state after a committed wait or end of slot is the one the preview described. Once an
ending is fixed the ledger and the wall are frozen, so nothing past its day is owed or hanging any more."""

from dataclasses import replace

from gotobeds_app.engine import (SLOT_HOURS, Due, EndSlotPreview, Next, Open, Slot, State, WaitPreview, World, apply, counter,
                                 holds_through, is_customer, is_shut)
from gotobeds_app.engine.marsh.written import note_written
from gotobeds_app.engine.counter.lapsing.pool_echo import pool_scenes

from .violation import END_SLOT_PREVIEW, WAIT_PREVIEW, Violation


def _entered(before: State, after: State, world: World, day: int, slot: Slot, invariant: str) -> list[Violation]:
    hours = 0 if is_shut(after, world, day, slot) else SLOT_HOURS[slot]
    found = [
        ("day", after.day, day), ("slot", after.slot, slot), ("hours_left", after.hours_left, hours),
        ("beat", after.beat, 0), ("turn", after.turn, before.turn + 1),
    ]
    return [Violation(invariant, f"{name} is {got} after the commit, the preview said {want}")
            for name, got, want in found if got != want]


def _lapsed(before: State, after: State) -> list[str]:
    return [beat for beat, result in after.results[len(before.results):] if result == "none"]


def _rings_gave_way(before: State, after: State, world: World, shown: tuple[Due, ...], invariant: str) -> list[Violation]:
    """Exactly the rings `shown` to give way left the wall as lapsed, in order, and none still hangs past its last day."""
    want = [d.ref for d in shown if d.kind == "ring"]
    got = [ring for ring, how in after.released[len(before.released):] if how == "lapsed"]
    found = [] if got == want else [Violation(invariant, f"{len(want)} rings previewed to give way {want}, {got} did")]
    if after.ending is None and any((last := holds_through(world, h)) is not None and last < after.day for h in after.wall):
        found.append(Violation(invariant, "a ring past its last day still hangs on the wall"))
    return found


def check_wait(before: State, after: State, preview: WaitPreview, world: World) -> list[Violation]:
    """`after` is what `preview` said `WaitFor` would do from `before`: the arrival's slot entered, and exactly the
    commissions the preview said fall due have lapsed and left the ledger."""
    found = _entered(before, after, world, preview.arrives.day, preview.slot, WAIT_PREVIEW)
    due = sorted(d.ref for d in preview.due if d.kind == "commission")
    if sorted(_lapsed(before, after)) != due:
        found.append(Violation(WAIT_PREVIEW, f"{len(due)} previewed to fall due {due}, lapsed {sorted(_lapsed(before, after))}"))
    if after.ending is None and any(o.due < after.day and not o.set_aside for o in after.ledger):
        found.append(Violation(WAIT_PREVIEW, "a commission past its day is still on the ledger"))
    return found + _rings_gave_way(before, after, world, preview.due, WAIT_PREVIEW)


def _settled(before: State, world: World, beat: str) -> str:
    """A settling trade's result: `"traded"` when the shop holds one of what it wants as the slot ends, else `"left"`."""
    return "traded" if any(before.held(r) > 0 for r in world.content.visit_by_id[beat].wants) else "left"


def _expected_results(before: State, preview: EndSlotPreview, world: World) -> list[tuple[str, str]]:
    """Each beat's own result, then the outcome of each remedy set aside its villager took (`Ahead.takes`). An ordinary
    customer records `"left"` only when turned away at the counter, the first beat ahead; one behind it records nothing."""
    outcomes = {o.visit: o.outcome or "" for o in before.ledger}
    out: list[tuple[str, str]] = []
    for i, a in enumerate(preview.ahead):
        if a.effect == "unseen":
            out += note_written(before, world, a.beat).results[len(before.results):]
        if a.effect not in ("commission", "asks_nothing") and not (a.effect == "leaves" and i > 0 and is_customer(world, a.beat)):
            out.append((a.beat, "seen" if a.effect == "unseen" else _settled(before, world, a.beat) if a.effect == "settles" else "left"))
        out += [(a.beat, "handed")] if a.collects else []
        out += [(v, outcomes[v]) for v in a.takes]
    return out


def _walked(before: State, world: World) -> list[str]:
    """The beats ahead in `before`, found by letting each go with `Next` in turn, as `EndSlot` lets them go: an ordinary
    customer let go unreached leaves no result, so the results alone cannot show one missing from the preview. A pool echo
    behind the counter is left out, as `EndSlot` lets it go as if it never came. Only the beat at the counter collects
    (docs/decisions/counter.md, "A promised remedy is set aside, and collected"), so one behind it goes with its jar out of sight."""
    out, state, echoes = list[str](), before, pool_scenes(world)
    while (beat := counter(state, world)) is not None and len(out) < 64:
        scene = world.content.scene_by_id.get(beat)
        behind = scene.collects if out and scene is not None else None
        out += [beat] if not out or beat not in echoes else []
        shelf = tuple((item, n) for item, n in state.stock if item != behind)
        gone = apply(replace(state, stock=shelf), Next(), world)
        state = gone if behind is None else replace(gone, stock=state.stock)
    return out


def check_end_slot(before: State, after: State, preview: EndSlotPreview, world: World) -> list[Violation]:
    """`after` is what `preview` said `EndSlot` would do: the next slot entered, each beat let go as its `effect` says,
    and exactly the commissions of `lapses` gone."""
    found = _entered(before, after, world, preview.arrives.day, preview.next_slot, END_SLOT_PREVIEW)
    if preview.hours_unspent != before.hours_left:
        found.append(Violation(END_SLOT_PREVIEW, f"{preview.hours_unspent} hours previewed unspent of {before.hours_left}"))
    new = after.results[len(before.results):]
    if [r for r in new if r[1] != "none"] != _expected_results(before, preview, world) \
            or [a.beat for a in preview.ahead] != _walked(before, world):
        found.append(Violation(END_SLOT_PREVIEW, "the beats let go are not the previewed ones, in order"))
    lapses = [d.ref for d in preview.lapses if d.kind == "commission"]
    if [b for b, r in new if r == "none"] != lapses:
        found.append(Violation(END_SLOT_PREVIEW, f"{len(lapses)} commissions previewed to lapse, others did"))
    opened = [Open(a.beat, a.due) for a in preview.ahead if a.effect == "commission" and a.due is not None]
    gone = set(lapses) | {v for a in preview.ahead for v in a.takes}
    want = tuple(replace(o, asking=False) for o in (*before.ledger, *opened) if o.visit not in gone)
    if after.ledger != want:
        found.append(Violation(END_SLOT_PREVIEW, "the ledger is not the previewed one"))
    return found + _rings_gave_way(before, after, world, preview.lapses, END_SLOT_PREVIEW)
