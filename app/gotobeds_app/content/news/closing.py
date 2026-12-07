"""The check on an idle closing's `when`: the vignettes a done slot takes in place of a draw (`engine/counter/idle.py`)."""

from collections.abc import Iterator

from ...engine import Content, Vignette, When
from ..problem import Problem
from ..returns.years_when import years_when
from ..when_checks import conditions


def closing_when(where: str, when: When | None) -> Iterator[Problem]:
    """The problems of an idle closing's `when`: each condition is on `years` and sound (`not_years` at its path
    otherwise)."""
    for at, c in conditions(when, where):
        yield from years_when(at, c, False)
        if c.years is None:
            yield Problem(at, "not_years")


def once_problems(where: str, vignette: Vignette, content: Content) -> Iterator[Problem]:
    """`unknown_id` at the `beat` of a `once` vignette's `when` that names a scene or visit content does not have."""
    beats = {v.id for v in content.visits} | {s.id for s in content.scenes}
    yield from (Problem(f"{at}.beat", "unknown_id") for at, c in conditions(vignette.when, f"{where}.when")
                if c.beat is not None and c.beat not in beats)


def closing_problems(where: str, vignette: Vignette, content: Content) -> Iterator[Problem]:
    """The problems of an idle vignette's `when` and `after`: `unknown_id` at `<where>.after` for a villager content does not have."""
    yield from closing_when(f"{where}.when", vignette.when)
    if vignette.after is not None and all(x.id != vignette.after for x in content.villagers):
        yield Problem(f"{where}.after", "unknown_id")
