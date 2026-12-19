"""Who the ordinary draw passes over on a day (`counter/customers.py`): the villagers the day's own beats bring, those with no
visit asking the wrong remedy on a day customers ask wrong, and those a broken promise keeps away
(`lapsing/stays_away.py`)."""

from ...content import Content, Visit


def theirs(content: Content, day: int) -> frozenset[str]:
    """The villagers the beats placed on `day` bring: each visit's villager and each scene's cast, in any slot."""
    played = content.played_by_day.get(day)
    beats = () if played is None else (b for bs in played.beats.values() for b in bs)
    out: set[str] = set()
    for b in beats:
        visit, scene = content.visit_by_id.get(b), content.scene_by_id.get(b)
        out |= {visit.villager} if visit is not None else set(scene.cast) if scene is not None else set()
    return frozenset(out)


def asks_wrong(visit: Visit) -> bool:
    """The remedy `visit` asks for is not the one it needs: a reply of it meets only the request."""
    return any(r.meets == "request" for r in visit.on_outcome.values())


def away_on(content: Content, day: int, villagers: tuple[str, ...], problems: dict[str, tuple[str, ...]],
            wrong: bool) -> frozenset[str]:
    """The villagers the draw passes over on `day`: those its own beats bring and, when customers ask wrong, those with no
    visit asking the wrong remedy."""
    none_wrong = {v for v in villagers if not any(asks_wrong(content.visit_by_id[x]) for x in problems[v])} if wrong else set[str]()
    return theirs(content, day) | none_wrong


def barred_on(windows: frozenset[tuple[str, int, int]], day: int) -> frozenset[str]:
    """The villagers whose `stays_away` window holds `day`."""
    return frozenset(who for who, first, last in windows if first <= day <= last)
