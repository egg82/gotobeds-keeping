"""The check on an idle closing's `when`: the vignettes a done slot takes in place of a draw (`engine/counter/idle.py`)."""

from collections.abc import Iterator

from ...engine import Content, Vignette, When
from ..problem import Problem
from ..returns.years_when import years_when
from ..when_checks import asked_when, conditions, hold_when


def closing_when(where: str, when: When | None, content: Content, listed: bool = False) -> Iterator[Problem]:
    """The problems of an idle closing's `when`: each condition is on `years`, `asked` or `calendar` and sound (`not_years` at
    its path otherwise; `calendar` is checked with every calendar `when`, `check_calendar_whens`); a closing on Ebba's list
    (`listed`) is on the `names` reading instead (`not_names`)."""
    for at, c in conditions(when, where):
        if listed:
            yield from hold_when(at, c, False)
            if c.hold != "names":
                yield Problem(at, "not_names")
            continue
        if c.asked is not None:
            yield from asked_when(content, at, c, False)
        elif c.calendar is None:
            yield from years_when(at, c, False)
            if c.years is None:
                yield Problem(at, "not_years")


def list_problems(where: str, vignette: Vignette, content: Content) -> Iterator[Problem]:
    """The problems of a closing on Ebba's list: `list_without_when`, `no_such_line` past the patrons' lines, and `moves_without_names`
    or `unknown_id` at `moves`."""
    if vignette.names is None:
        if vignette.moves is not None:
            yield Problem(f"{where}.moves", "moves_without_names")
        return
    if vignette.when is None:
        yield Problem(f"{where}.names", "list_without_when")
    if vignette.names > sum(1 for v in content.villagers if v.role == "patron"):
        yield Problem(f"{where}.names", "no_such_line")
    if vignette.moves is not None and all(x.id != vignette.moves for x in content.lines):
        yield Problem(f"{where}.moves", "unknown_id")


def closing_problems(where: str, vignette: Vignette, content: Content) -> Iterator[Problem]:
    """The problems of an idle vignette's `when` and `after`: `unknown_id` at `<where>.after` for a villager content does not have."""
    yield from closing_when(f"{where}.when", vignette.when, content, vignette.names is not None)
    yield from list_problems(where, vignette, content)
    if vignette.after is not None and all(x.id != vignette.after for x in content.villagers):
        yield Problem(f"{where}.after", "unknown_id")
