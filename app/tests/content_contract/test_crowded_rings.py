"""A crowded night of one villager's rings (two or more rings a visit hangs falling due the same day with a one-night
slack) must be one the diagnosis settles, read from fields alone: (a) the colliding rings include the one whose release
`meets: real_problem`; (b) dropping any one ring of the colliding set leaves every other ring the visit hangs finishable,
while dropping a ring outside it does not free the crowded night. The control is the pairing that put the ferryman and
the girl on one night with the almswoman alone, which fails (a)."""
from dataclasses import replace

from gotobeds_app.engine import Content, Slot, Visit, World
from gotobeds_app.engine.back_room.wall import SLACK_DAYS
from gotobeds_app.services import shipped

LIB = shipped()
WORLD = LIB.world()


def _windows(world: World, visit: Visit, day: int) -> dict[str, tuple[int, int]]:
    """Each dated ring `visit` hangs, by id: its due day once hung on `day`, and its last day."""
    rings = {r.id: r for r in world.content.rings}
    out: dict[str, tuple[int, int]] = {}
    for rid in visit.hangs:
        ring = rings[rid]
        if ring.due is not None:
            due = world.calendar.next_on(day, *ring.due)
            out[rid] = (due, due + (SLACK_DAYS if ring.slack is None else ring.slack) - 1)
    return out


def _finishable(world: World, windows: dict[str, tuple[int, int]]) -> bool:
    """Every ring renewed on an open night of its own: no run of nights holds more rings wholly inside it than it has
    open nights (Hall's condition, which is exact for jobs of one night each)."""
    if not windows:
        return True
    first, last = min(a for a, _ in windows.values()), max(b for _, b in windows.values())
    for a in range(first, last + 1):
        for b in range(a, last + 1):
            inside = sum(a <= s and e <= b for s, e in windows.values())
            if inside > sum(not world.calendar.is_closed(n, Slot.NIGHT) for n in range(a, b + 1)):
                return False
    return True


def _real_problem_rings(world: World, visit: Visit) -> set[str]:
    return {world.releases[r.releases].ring for r in visit.on_outcome.values()
            if r.releases is not None and r.meets == "real_problem"}


def crowd_faults(world: World) -> list[str]:
    """What breaks the rule, for every crowded night of a visit's rings in `world`'s content."""
    placed = {b: d.day for d in world.content.days.played for beats in d.beats.values() for b in beats}
    faults: list[str] = []
    for visit in world.content.visits:
        if visit.id not in placed:
            continue
        windows = _windows(world, visit, placed[visit.id])
        nights: dict[int, list[str]] = {}
        for rid, (due, end) in windows.items():
            if due == end:
                nights.setdefault(due, []).append(rid)
        for night, crowd in nights.items():
            if len(crowd) < 2:
                continue
            if not _real_problem_rings(world, visit) & set(crowd):
                faults.append(f"{visit.id} night {night}: {crowd} hold no ring whose release meets the real problem")
            for rid in crowd:
                if not _finishable(world, {k: v for k, v in windows.items() if k != rid}):
                    faults.append(f"{visit.id} night {night}: dropping {rid} leaves the others unfinishable")
            for rid in set(windows) - set(crowd):
                if _finishable(world, {k: v for k, v in windows.items() if k != rid}):
                    faults.append(f"{visit.id} night {night}: dropping {rid}, outside the crowd, frees it")
    return faults


def _with_dates(dates: dict[str, tuple[int, int]]) -> World:
    content: Content = WORLD.content
    rings = tuple(replace(r, due=dates[r.id]) if r.id in dates else r for r in content.rings)
    return replace(WORLD, content=replace(content, rings=rings))


def _crowds(world: World) -> int:
    return sum(1 for r in world.content.rings if r.slack == 1)


def test_the_shipped_crowded_night_holds_the_wrong_ring_and_only_the_diagnosis_frees_it() -> None:
    assert _crowds(WORLD) >= 2, "the shipped content has no ring with a one-night slack, so nothing here was checked"
    assert crowd_faults(WORLD) == []


def test_the_ferryman_and_the_girl_on_one_night_with_the_almswoman_alone_fails() -> None:
    c1 = _with_dates({"sedge_ferry": (3, 17), "sedge_alms": (3, 20), "sedge_girl": (3, 17)})
    assert crowd_faults(c1) == ["wat_sedge_rings night 44: ['sedge_ferry', 'sedge_girl'] hold no ring whose release "
                                "meets the real problem"]


def test_three_rings_on_one_night_still_crowd_it_whichever_one_is_dropped() -> None:
    every = _with_dates({r: (3, 19) for r in ("sedge_ferry", "sedge_alms", "sedge_girl")})
    assert crowd_faults(every) == [f"wat_sedge_rings night 46: dropping {r} leaves the others unfinishable"
                                   for r in ("sedge_ferry", "sedge_alms", "sedge_girl")]

