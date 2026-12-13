"""What counts as a mark (docs/decisions/principles.md, "Every choice leaves a mark the player can see or hear"): content
keyed through a `when` on how a visit ended, which the player meets in play before the ending day.

A visit's **ways** are the results it can end in, each a choice token: each result a reply records (`outcomes_of`),
`"declined"` when it can be turned down, `"none"` when it has a due day it can lapse past, `"left"` when an ask or trade
can be let go, or a diagnosis with no due day, and `"traded"` for a trade. A **mark** is a `beat` condition that names
some of a visit's ways and not all of them, so which way the player chose decides whether it holds; a `when` on a first
visit also reads its second chance (`engine/passing/stood.py`, `stands`). A `first_case` condition naming one of
`right` and `wrong` is a mark too (`engine/standing/first_case.py`). A **reader** of a token is a scene or visit
placed on a played day before the ending day, a riding scene, or a news line, whose `when` holds a mark naming it and
reads no ending (`ending`, `door`, `fiction`). Book entries are a record of the choice, not a mark.

A news line is a mark in one more case: its `when` reads a patron's `trust` band, a patron's `way`, or the `years` spent or
left, naming some of that reading's states and not all of them, since how the player has kept the shop decides which one
holds (`is_news_mark`). A scene or visit keyed so is not counted, and neither is a rumour: it has no `when`, and is told on
its day to every player alike.

A `ring` condition on `lapsed` names the token of each reply whose `lapses` field names that ring. A `lapsed` condition
names the `"none"` token of each visit it reads that has a reply whose outcome it names; `"never"` names none.

`unread` is the coverage check: every token of a visit placed before the ending day has a reader, except a visit whose
last open day has no played day after it before the ending day (an offer whose due day runs into the ending), and a
visit with a single way. What is still unread is held in `held.json` under an issue, a list that may only shrink (`app/tests/marks_contract/test_mark_coverage.py`).
`mark_beats` and `mark_news` are what the simulator's density check counts (`sim/story/marks.py`)."""

import json
from collections.abc import Iterator
from pathlib import Path

from ...engine import BANDS, WAY_STATES, YEARS_BANDS, YEARS_LEFT, Content, Visit, When
from ..load import Library
from ..when_checks import last_open, outcomes_of, placed_days

HELD_FILE = Path(__file__).with_name("held.json")
ENDING_KEYS = ("ending", "door", "fiction")

Token = tuple[str, str]
"""(visit id, a way it ended)."""


def ways(library: Library, visit: Visit) -> frozenset[str]:
    """The results `visit` can end in: never `declined` for a guided First, which the page does not offer to turn down."""
    own = outcomes_of(library.content, library.threadings, library.unthreadings, visit, library.callings, library.forgettings)
    lapses = visit.due_in_days is not None
    lets_go = "left" in visit.leaves and (visit.kind in ("ask", "trade") or not lapses)
    return frozenset({*own, *(["declined"] if "declined" in visit.leaves and not visit.guided else []), *(["none"] if lapses else []),
                      *(["left"] if lets_go else []), *(["traded"] if visit.kind == "trade" else [])})


def _read_through(content: Content) -> dict[str, tuple[str, ...]]:
    """Each visit with the visits a condition on it reads: itself and its second chance."""
    return {v.id: (v.id, *((s,) if (s := content.second_chance.get(v.id)) is not None else ())) for v in content.visits}


def named(library: Library, c: When) -> frozenset[Token]:
    """The tokens condition `c` names when it is a mark, else none."""
    content = library.content
    if c.ring is not None and "lapsed" in c.states:
        return frozenset((v.id, k) for v in content.visits for k, r in v.on_outcome.items() if r.lapses == c.ring)
    if c.lapsed is not None:
        return frozenset((v, "none") for v in c.lapsed if (f := content.visit_by_id.get(v)) is not None and set(c.states) & set(f.on_outcome))
    if c.beat is None or c.beat not in content.visit_by_id:
        return frozenset()
    every = {(v, w) for v in _read_through(content)[c.beat] for w in ways(library, content.visit_by_id[v])}
    hit = frozenset(t for t in every if t[1] in c.states)
    return hit if hit and len(hit) < len(every) else frozenset()


def is_mark(library: Library, when: When | None) -> bool:
    """`when` holds a mark and reads no ending."""
    if when is None or _reads_ending(when):
        return False
    return any(named(library, c) or _on_first_case(c) for c in when.conditions)


def _reads_ending(when: When) -> bool:
    return any(getattr(c, k) is not None for c in when.conditions for k in ENDING_KEYS)


def _on_first_case(c: When) -> bool:
    """`c` reads a regular's first case of the season as right or as wrong, not both: how the player served it decides
    whether it holds. It names no token, since the pool visits it reads are drawn, not placed."""
    return c.first_case is not None and len({"right", "wrong"} & set(c.states)) == 1


def _states_of(c: When) -> tuple[str, ...]:
    """Every state the aggregate reading `c` keys on can take, or none when `c` keys on something else."""
    if c.trust is not None:
        return BANDS
    if c.way is not None:
        return WAY_STATES
    if c.years is not None:
        return YEARS_LEFT if c.years == "left" else tuple(band for band, _ in YEARS_BANDS)
    return ()


def _on_aggregate(c: When) -> bool:
    """`c` reads trust, way or years and names some of its states and not all, so what the player did decides whether it holds."""
    every = set(_states_of(c))
    return bool(every) and 0 < len(every & set(c.states)) < len(every)


def is_news_mark(library: Library, when: When | None) -> bool:
    """`when` is a mark, or reads an aggregate (trust, way, years) as a partial set of its states, and reads no ending."""
    if when is None or _reads_ending(when):
        return False
    return is_mark(library, when) or any(_on_aggregate(c) for c in when.conditions)


def _hosts(library: Library) -> Iterator[When | None]:
    """The `when` of everything a player meets in play before the ending day: placed scenes and visits, riding
    scenes, and news lines."""
    content = library.content
    end = content.endings.day if content.endings is not None else None
    days = placed_days(content)
    riding = {r.scene for r in content.days.riding}
    for entry in (*content.scenes, *content.visits):
        day = days.get(entry.id)
        if entry.id in riding or (day is not None and (end is None or day < end)):
            yield entry.when
    for holder in (*content.villagers, *content.visits):
        yield from (n.when for n in holder.news)


def tokens(library: Library) -> frozenset[Token]:
    """Every token a check covers: each way of each visit placed before the ending day, but an offer's whose due day runs
    into the ending."""
    content = library.content
    end = content.endings.day if content.endings is not None else None
    days, played = placed_days(content), sorted(d.day for d in content.days.played)
    out: set[Token] = set()
    for v in content.visits:
        day = days.get(v.id)
        if day is None or (end is not None and day >= end) or len(ways(library, v)) == 1:
            continue
        last = last_open(content, v.id, day) if v.on_outcome else day
        if end is not None and not any(last < d < end for d in played):
            continue
        out |= {(v.id, w) for w in ways(library, v)}
    return frozenset(out)


def unread(library: Library) -> frozenset[Token]:
    """The covered tokens no reader names."""
    read: set[Token] = set()
    for when in _hosts(library):
        if is_mark(library, when) and when is not None:
            read |= {t for c in when.conditions for t in named(library, c)}
    return tokens(library) - read


def load_held(path: Path = HELD_FILE) -> dict[Token, int]:
    """The held tokens, each with its issue."""
    return {(str(h["visit"]), str(h["state"])): int(h["issue"]) for h in json.loads(path.read_text())["held"]}


def mark_beats(library: Library) -> frozenset[str]:
    """The scenes and visits whose `when` is a mark."""
    content = library.content
    return frozenset(e.id for e in (*content.scenes, *content.visits) if is_mark(library, e.when))


def mark_news(library: Library) -> frozenset[str]:
    """The news lines whose `when` is a news mark (`is_news_mark`)."""
    content = library.content
    return frozenset(n.line for h in (*content.villagers, *content.visits) for n in h.news if is_news_mark(library, n.when))
