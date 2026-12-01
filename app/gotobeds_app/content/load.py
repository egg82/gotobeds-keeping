"""Reads the content files and hands them to the pure parsers and checks; the only I/O in content loading."""

import json
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from types import MappingProxyType
from typing import Any

from ..engine import CONTENT_KINDS, Calendar, Content, World, content_from_data
from ..minigames import ring
from ..minigames.diagnosis import Case
from .calendar import load_calendar
from .cases import cases_from_data
from .checks import Problem, check_content
from .diagnosis import CaseDiagnosis
from .threadings import check_threadings, threadings_from_data

DATA = Path(__file__).with_name("data")
NO_THREADINGS: Mapping[str, ring.Case] = MappingProxyType({})


class ContentCheckError(ValueError):
    """The content parsed but failed the load-time checks; `problems` holds every one found."""

    def __init__(self, problems: tuple[Problem, ...]) -> None:
        super().__init__("; ".join(f"{p.where}: {p.reason}" for p in problems))
        self.problems = problems


@dataclass(frozen=True)
class Library:
    """The checked content, its diagnosis cases by id, the calendar it was checked against, and its ring threading
    cases by id (none unless given)."""
    content: Content
    cases: Mapping[str, Case]
    calendar: Calendar
    threadings: Mapping[str, ring.Case] = NO_THREADINGS

    def world(self) -> World:
        """What a save is played against: the calendar, the content and each case as the engine's `Diagnosis`."""
        return World(self.calendar, self.content, {id: CaseDiagnosis(case) for id, case in self.cases.items()})


def _read(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def load_content(data_dir: Path = DATA, calendar: Calendar | None = None) -> Library:
    """The content in `data_dir` (one `<kind>.json` per kind, plus `cases.json` and `threadings.json`), checked against
    `calendar` (the shipped one when None). Raises `ContentFormatError` for malformed data, `ContentCheckError` when checks fail."""
    cal = calendar if calendar is not None else load_calendar()
    content = content_from_data({kind: _read(data_dir / f"{kind}.json") for kind in CONTENT_KINDS})
    cases = cases_from_data(_read(data_dir / "cases.json"))
    threadings = threadings_from_data(_read(data_dir / "threadings.json"))
    problems = check_content(content, cal, cases) + check_threadings(threadings)
    if problems:
        raise ContentCheckError(problems)
    return Library(content, MappingProxyType(cases), cal, MappingProxyType(threadings))
