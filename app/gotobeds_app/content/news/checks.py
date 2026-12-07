"""A `when` on `said` names a news line that exists and that a visit can write into `State.said`: a candidate that has a
`when` of its own (`counter/news.py`), since no other line is recorded and a condition on one could never hold."""

from collections.abc import Iterator

from ...engine import SAID_STATES, Content, News, When
from ..problem import Problem


def news_candidates(content: Content) -> Iterator[tuple[str, str, News]]:
    """Every news candidate: its path, the visit it belongs to (empty for a villager's own), and the candidate."""
    for i, v in enumerate(content.visits):
        yield from ((f"visits[{i}].news[{j}]", v.id, n) for j, n in enumerate(v.news))
    for i, p in enumerate(content.villagers):
        yield from ((f"villagers[{i}].news[{j}]", "", n) for j, n in enumerate(p.news))


def check_speaker_news(content: Content) -> Iterator[Problem]:
    """`unknown_id` at `villagers[i].news[j].line` for a line content does not have; the speaker's lines' reach; and the
    idle closings' `when` and `after`."""
    known = {x.id for x in content.lines}
    yield from (Problem(f"{w}.line", "unknown_id") for w, beat, n in news_candidates(content) if not beat and n.line not in known)
    yield from check_speaker_reach(content)
    from .closing import closing_problems, once_problems  # closing.py reads when_checks, which reads this module
    idle = content.idle
    for i, v in enumerate(idle.vignettes if idle is not None else ()):
        yield from closing_problems(f"idle.vignettes[{i}]", v, content)
    for i, v in enumerate(idle.once if idle is not None else ()):
        yield from once_problems(f"idle.once[{i}]", v, content)


def check_speaker_reach(content: Content) -> Iterator[Problem]:
    """`unreachable_news` at `visits[i].news` for a customer pool visit with no news of its own whose villager carries news
    candidates: a visit with no list says no news, so the villager's lines would never reach it (`counter/news.py`). Only
    pool visits are checked: story visits are placed beats, not draws, so they cannot strand an ordered line."""
    speakers = {p.id for p in content.villagers if p.news}
    pool = content.customers.visits if content.customers is not None else frozenset[str]()
    yield from (Problem(f"visits[{i}].news", "unreachable_news") for i, v in enumerate(content.visits)
                if v.kind == "diagnosis" and v.id in pool and v.villager in speakers and not v.news)


def said_when(content: Content, where: str, when: When, is_visit: bool) -> Iterator[Problem]:
    """`unknown_id` at `<where>.said` for a line content does not have, `never_said` for one no candidate with a `when`
    carries, and `unknown_state` at `<where>.is[j]` for a state that is not in `SAID_STATES`, and, on a visit's own `when`, `unsettled_state`: a
    line can still be said, so a visit may not wait on it, as on the hold."""
    if all(x.id != when.said for x in content.lines):
        yield Problem(f"{where}.said", "unknown_id")
    elif all(n.line != when.said or n.when is None for _, _, n in news_candidates(content)):
        yield Problem(f"{where}.said", "never_said")
    for j, x in enumerate(when.states):
        if x not in SAID_STATES:
            yield Problem(f"{where}.is[{j}]", "unknown_state")
        elif is_visit:
            yield Problem(f"{where}.is[{j}]", "unsettled_state")
