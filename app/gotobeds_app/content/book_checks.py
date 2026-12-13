"""The account book's load-time checks: `unknown_id` at `book.pages[i].villager` for a page naming no villager, `unknown_id` at
`book.pages[i].remedy` for a page naming no counter remedy, then,
when the book has any page, `missing_page` at `villagers[i]` for each villager without one; with an opening, `missing_backdrop`
at `book.opening.lines[i]` for a line of its scene that names no backdrop, `unknown_id` at `book.opening.news` for a line not in its scene, `after_went`
at `book.opening.ebba[i].on` for an entry of Ebba's dated after the day she walked out (`book.opening.went`, compared
within a calendar year, through the calendar), and `not_went_day` at `endings.endings[i].figures[j].day` for a day that is not
that date's anniversary on the Everyone else ending, where she crosses the causeway on the day she went (the reasons and
their `where` paths: `content/__init__.py`)."""

from collections.abc import Iterator
from datetime import date

from ..engine import Calendar, Content
from .checks import Problem


def check_book(content: Content, calendar: Calendar) -> tuple[Problem, ...]:
    return tuple(_book(content, calendar))


def _book(content: Content, calendar: Calendar) -> Iterator[Problem]:
    villagers = {v.id for v in content.villagers}
    remedies = {r.id for r in content.remedies}
    pages = {p.villager for p in content.book.pages}
    for i, page in enumerate(content.book.pages):
        if page.villager not in villagers:
            yield Problem(f"book.pages[{i}].villager", "unknown_id")
        if page.remedy is not None and page.remedy not in remedies:
            yield Problem(f"book.pages[{i}].remedy", "unknown_id")
    if pages:
        yield from (Problem(f"villagers[{i}]", "missing_page") for i, v in enumerate(content.villagers) if v.id not in pages)
    opening = content.book.opening
    if opening is None:
        return
    scene = next((s for s in content.scenes if s.id == opening.scene), None)
    lines = {ln.id: ln for ln in content.lines}
    yield from (Problem(f"book.opening.lines[{i}]", "missing_backdrop")
                for i, lid in enumerate(scene.lines if scene is not None else ()) if lines[lid].backdrop is None)
    if scene is not None and opening.news not in scene.lines:
        yield Problem("book.opening.news", "unknown_id")
    yield from (Problem(f"book.opening.ebba[{i}].on", "after_went")
                for i, e in enumerate(opening.ebba) if _placed(calendar, e.on) > _placed(calendar, opening.went))
    for i, ending in enumerate(content.endings.endings if content.endings is not None else ()):
        for k, f in enumerate(ending.figures):
            if ending.kind == "everyone_else" and f.who == "ebba" and f.day is not None:
                on = calendar.date_of(f.day)
                if (on.month, on.day) != opening.went:
                    yield Problem(f"endings.endings[{i}].figures[{k}].day", "not_went_day")


def _placed(calendar: Calendar, md: tuple[int, int]) -> int:
    """The game day (month, day) falls on in the calendar year of the first day. Dates carry no year, so entries are
    compared within that one year."""
    january = 1 - (calendar.first_day - date(calendar.first_day.year, 1, 1)).days
    return calendar.next_on(january, *md)
