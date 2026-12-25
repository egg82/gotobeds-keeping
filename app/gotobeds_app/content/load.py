"""Reads the content files and hands them to the pure parsers and checks; the only I/O in content loading."""

import json
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from types import MappingProxyType
from typing import Any

from ..engine import CONTENT_KINDS, OPTIONAL_CONTENT_KINDS, Calendar, Content, World, content_from_data
from ..engine.passing.kept import Kept
from ..minigames import forget, ring
from ..minigames.diagnosis import Case
from .calendar import load_calendar
from .callings import BottleCalling, callings_from_data, check_callings
from .daylight import check_daylight
from .cases import cases_from_data, serious_of
from .ceilings import check_ceilings
from .source_checks import check_capped
from .checks import Problem, check_content
from .diagnosis import CaseDiagnosis
from .keeping import RingKeeping, RingKnot, RingRelease
from .book_checks import check_book
from .deadline_checks import check_deadlines
from .known.checks import check_known
from .forgettings import HearthForgetting, HearthSmoke, check_affordable, check_bound, check_forgettings, forgettings_from_data
from .grimoire_checks import check_achievements, check_grimoire
from .endings.checks import check_endings
from .endings.let_go_checks import check_let_go
from .threadings import check_knots, check_rings, check_threadings, knots_of, threadings_from_data
from .rings.tied_released import check_tied_released
from .unthread_checks import check_unthreadings
from .unthreadings import Unthreading, unthreadings_from_data
from .terms.readers import check_term_readers
from .offers.second_chance import check_second_chances
from .saltcote.checks import check_saltcote
from .offers.asker_echo import check_asker_echoes
from .customers.serious import check_serious, check_serious_echoes, shipped_held
from .customers.states import check_pool_states
from .when_checks import check_echoes, check_whens
from .news.by_season import check_news_seasons
from .news.order import check_news_order
from .news.first_case import check_first_cases
from .news.calendar_when import check_calendar_whens
from .dressing.checks import check_dressing
from .openings.checks import check_openings
from .openings.requests import check_requests
from .variants.checks import check_variants
from .variants.reads import with_reads

DATA = Path(__file__).with_name("data")
IN_FOLDER = {"idle": Path("front", "idle.json"), "shelves": Path("front", "shelves.json"), "endings": Path("story", "endings.json"),
             "achievements": Path("account", "achievements.json"), "exits": Path("counter", "exits.json"),
             "introductions": Path("front", "introductions.json"), "customers": Path("counter", "customers.json"),
             "days_passed": Path("counter", "days_passed.json"), "years_marks": Path("workings", "years_marks.json"),
             "dressing": Path("room", "dressing.json"), "lots": Path("counter", "lots.json")}
"""Content kinds whose file is not `<kind>.json` at the top of the data directory."""
NO_THREADINGS: Mapping[str, ring.Case] = MappingProxyType({})
NO_UNTHREADINGS: Mapping[str, Unthreading] = MappingProxyType({})
NO_CALLINGS: Mapping[str, BottleCalling] = MappingProxyType({})
NO_FORGETTINGS: Mapping[str, forget.Case] = MappingProxyType({})


class ContentCheckError(ValueError):
    """The content parsed but failed the load-time checks; `problems` holds every one found."""

    def __init__(self, problems: tuple[Problem, ...]) -> None:
        super().__init__("; ".join(f"{p.where}: {p.reason}" for p in problems))
        self.problems = problems


@dataclass(frozen=True)
class Library:
    """The checked content, its diagnosis cases by id, the calendar it was checked against, and its ring threading
    cases by id, its releasing cases by id, its calling cases by id and its forgetting cases by id (none unless given)."""
    content: Content
    cases: Mapping[str, Case]
    calendar: Calendar
    threadings: Mapping[str, ring.Case] = NO_THREADINGS
    unthreadings: Mapping[str, Unthreading] = NO_UNTHREADINGS
    callings: Mapping[str, BottleCalling] = NO_CALLINGS
    forgettings: Mapping[str, forget.Case] = NO_FORGETTINGS
    knots: frozenset[str] = frozenset()
    """The threading cases marked `everyday`: daylight knots, tied at the counter."""
    serious: frozenset[str] = frozenset()
    """The diagnosis cases marked `serious`: they worsen untreated, and their echoes name the ailment."""

    def world(self) -> World:
        """What a save is played against: the calendar, the content, each diagnosis case as the engine's `Diagnosis`,
        each threading case as its `Keeping`, each releasing case as its `Release`, each calling case as its `Calling`,
        each forgetting case as its `Forgetting` (a smoke as its `Daylit`) and each knot as its `Daylit`. Built once per
        library: the engine keeps readings against the world it is asked with (`engine/passing/kept.py`), so every run
        and check of one library shares them."""
        kept = _worlds.of(self)
        if None not in kept:
            kept[None] = self._built()
        return kept[None]

    def _built(self) -> World:
        return World(self.calendar, self.content, {id: CaseDiagnosis(case, id in self.serious) for id, case in self.cases.items()},
                     {id: RingKeeping(case) for id, case in self.threadings.items()},
                     {id: RingRelease(u.ring, u.case, u.card) for id, u in self.unthreadings.items()}, self.callings,
                     {id: HearthForgetting(case) for id, case in self.forgettings.items() if not case.smoke},
                     {id: RingKnot(self.threadings[id]) for id in self.knots},
                     {id: HearthSmoke(case) for id, case in self.forgettings.items() if case.smoke})


_worlds = Kept[None, World]()


def _read(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def kind_path(data_dir: Path, kind: str) -> Path:
    """Where a content kind's file is in `data_dir`."""
    return data_dir / IN_FOLDER.get(kind, Path(f"{kind}.json"))


def _sizes(data_dir: Path, content: Content, cases: Mapping[str, Case], callings: Mapping[str, BottleCalling],
           threadings: Mapping[str, ring.Case], unthreadings: Mapping[str, Unthreading],
           forgettings: Mapping[str, forget.Case]) -> tuple[Problem, ...]:
    """The size plan's problems (`ceilings/`), when `data_dir` has a plan."""
    plan = data_dir / "workings" / "ceilings.json"
    return check_ceilings(content, cases, callings, threadings, unthreadings, forgettings, _read(plan)) if plan.exists() else ()


def load_content(data_dir: Path = DATA, calendar: Calendar | None = None) -> Library:
    """The content in `data_dir` (one `<kind>.json` per kind, an optional kind's file read only when present, plus
    `cases.json`, `threadings.json`, and `unthreadings.json`, `callings.json`, `workings/forgettings.json` and the size plan `workings/ceilings.json` when present; the `idle` and `shelves` kinds are in `front/`, `endings` in `story/`), checked against `calendar` (the shipped one when None). Raises
    `ContentFormatError` for malformed data, `ContentCheckError` when checks fail."""
    cal = calendar if calendar is not None else load_calendar()
    files = {kind: kind_path(data_dir, kind) for kind in (*CONTENT_KINDS, *OPTIONAL_CONTENT_KINDS)}
    content = content_from_data({kind: _read(path) for kind, path in files.items()
                                 if kind in CONTENT_KINDS or path.exists()})
    cases_data = _read(data_dir / "cases.json")
    cases, serious = cases_from_data(cases_data), serious_of(cases_data)
    threadings_data = _read(data_dir / "threadings.json")
    threadings = threadings_from_data(threadings_data)
    knots = knots_of(threadings_data)
    unthreadings_file = data_dir / "unthreadings.json"
    unthreadings = unthreadings_from_data(_read(unthreadings_file)) if unthreadings_file.exists() else {}
    callings_file = data_dir / "callings.json"
    callings = callings_from_data(_read(callings_file)) if callings_file.exists() else {}
    forgettings_file = data_dir / "workings" / "forgettings.json"
    forgettings = forgettings_from_data(_read(forgettings_file)) if forgettings_file.exists() else {}
    content = with_reads(content, threadings, unthreadings, callings, forgettings)
    problems = (check_content(content, cal, cases) + check_threadings(threadings) + check_rings(content, threadings)
                + check_unthreadings(content, unthreadings) + check_tied_released(content, threadings, unthreadings)
                + check_book(content, cal)
                + check_callings(content, callings) + check_daylight(content, {"bottle": callings, "knot": {k: RingKnot(threadings[k]) for k in knots},
                                                                  "smoke": {k: HearthSmoke(c) for k, c in forgettings.items() if c.smoke}})
                + check_knots(content, threadings, knots) + check_forgettings(content, forgettings)
                + check_affordable(content, cal, forgettings) + check_bound(content, cal, forgettings)
                + tuple(check_capped(content, callings, forgettings))
                + check_whens(content, threadings, unthreadings, callings, forgettings) + check_calendar_whens(content, cal) + tuple(check_news_seasons(content, cal))
                + tuple(check_pool_states(content, threadings, unthreadings, callings, forgettings))
                + tuple(check_news_order(content, cal)) + tuple(check_first_cases(content, cases, cal))
                + check_deadlines(content, cal) + tuple(check_known(content, cal))
                + check_grimoire(content, threadings, unthreadings, callings, forgettings, cases)
                + check_saltcote(content, cal, threadings, unthreadings) + check_echoes(content) + tuple(check_serious(content, cases, serious))
                + tuple(check_serious_echoes(content, cases, serious, shipped_held()))
                + tuple(check_asker_echoes(content, threadings, unthreadings, callings, forgettings))
                + check_term_readers(content) + check_second_chances(content)
                + tuple(check_let_go(content, threadings, unthreadings, callings, forgettings))
                + check_endings(content, cal) + check_achievements(content) + tuple(check_dressing(content)) + tuple(check_openings(content))
                + tuple(check_requests(content, threadings, unthreadings, callings, forgettings)) + tuple(check_variants(content))
                + _sizes(data_dir, content, cases, callings, threadings, unthreadings, forgettings))
    if problems:
        raise ContentCheckError(problems)
    return Library(content, MappingProxyType(cases), cal, MappingProxyType(threadings), MappingProxyType(unthreadings),
                   MappingProxyType(callings), MappingProxyType(forgettings), knots, serious)
