"""The bases that still step aside by hand (#1109): a `when` that lists all but some states of a beat a sibling takes.
`hand_listed.json` beside it holds every one, and `tests/content_contract/checks/variants/test_hand_lists.py` fails a
base that is not in it and an entry that no longer is one, so the list only shrinks.

A group is a set of entries that compete for one moment: the scenes and visits placed in one day and slot, the riding
list, one close group, one visit's opening lines, one visit's news candidates, one dressing place's options. Per group
and beat X, the base is the member naming the most states of X (at least two, not all of them); it counts when a
sibling names states of X that the base does not (a variant), and the base plus its variants leave out of X's states
only unsettled ones (`open`, `owed`, `unmet`: the states writers trim as unreachable by the day). Those left out are
`gap`. A news line repeats across a villager's visits and counts once per beat."""

import json
from collections import defaultdict
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from pathlib import Path

from ...engine import Content, When, World
from ...engine.counter.news import candidates

HELD_FILE = Path(__file__).with_name("hand_listed.json")
UNSETTLED = frozenset({"open", "owed", "unmet"})

Group = tuple[str, str, list[tuple[str, When | None]]]
"""A kind (`slot`, `riding`, `close`, `opening`, `news`, `dressing`), its name and its members' ids with their `when`."""


@dataclass(frozen=True)
class HandListed:
    kind: str
    group: str
    base: str
    beat: str
    gap: frozenset[str]


def held() -> list[dict[str, str]]:
    return json.loads(HELD_FILE.read_text(encoding="utf-8"))["held"]


def groups_of(world: World) -> Iterator[Group]:
    """Every group of entries that compete for one moment (module docstring)."""
    c = world.content

    def when_of(beat: str) -> When | None:
        e = c.visit_by_id.get(beat) or c.scene_by_id.get(beat)
        return None if e is None else e.when

    for d in c.days.played:
        for slot, beats in d.beats.items():
            yield "slot", f"day {d.day} {slot.name.lower()}", [(b, when_of(b)) for b in beats]
    yield "riding", "riding", [(r.scene, when_of(r.scene)) for r in c.days.riding]
    if c.endings is not None and c.endings.close is not None:
        for part, gs in (("finale", c.endings.close.finale), ("pool", c.endings.close.pool)):
            for i, g in enumerate(gs):
                yield "close", f"close.{part}[{i}]", [(s, when_of(s)) for s in g.scenes]
    for v in c.visits:
        if v.opening_when:
            yield "opening", f"{v.id}.opening", list(zip(v.opening, v.opening_when, strict=True))
        news = candidates(world, v)
        if any(n.when is not None for n in news):
            yield "news", f"{v.id}.news", [(n.line, n.when) for n in news]
    if c.dressing is not None:
        for p in c.dressing.places:
            yield "dressing", f"dressing.{p.id}", [(f"{p.id}:{o.prop}:{k}", o.when) for k, o in enumerate(p.options)]


def beat_ids(content: Content) -> set[str]:
    return {v.id for v in content.visits} | {s.id for s in content.scenes}


def hand_listed(beats: set[str], groups: Iterator[Group] | list[Group], states: Callable[[str], frozenset[str]]) -> list[HandListed]:
    """The hand-listed bases in `groups` keying `beats`, `states(beat)` being every state a beat can stand in."""
    out: list[HandListed] = []
    seen_news: set[tuple[str, str]] = set()
    for kind, name, members in groups:
        on_beat: dict[str, list[tuple[str, frozenset[str]]]] = defaultdict(list)
        for m, w in members:
            for cond in (w.conditions if w is not None else ()):
                if cond.beat in beats:
                    on_beat[cond.beat].append((m, frozenset(cond.states)))
        for beat, keyed in on_beat.items():
            every = states(beat)
            base, mine = max(keyed, key=lambda x: len(x[1]))
            sibs = [t for o, t in keyed if o != base and not t & mine]
            if len(mine) < 2 or mine >= every or not sibs:
                continue
            gap = every - mine - frozenset().union(*sibs)
            if not gap <= UNSETTLED or (kind == "news" and (base, beat) in seen_news):
                continue
            if kind == "news":
                seen_news.add((base, beat))
            out.append(HandListed(kind, name, base, beat, gap))
    return out
