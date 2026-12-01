"""The account book's load-time checks (the reasons and their `where` paths: `content/__init__.py`)."""

from collections.abc import Iterator

from ..engine import Content
from .checks import Problem


def check_book(content: Content) -> tuple[Problem, ...]:
    return tuple(_book(content))


def _book(content: Content) -> Iterator[Problem]:
    villagers = {v.id for v in content.villagers}
    pages = {p.villager for p in content.book.pages}
    for i, page in enumerate(content.book.pages):
        if page.villager not in villagers:
            yield Problem(f"book.pages[{i}].villager", "unknown_id")
    if pages:
        yield from (Problem(f"villagers[{i}]", "missing_page") for i, v in enumerate(content.villagers) if v.id not in pages)
