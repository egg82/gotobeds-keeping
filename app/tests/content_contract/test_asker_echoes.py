"""Every outcome an ask visit records for a pick that meets the request has an echo scene with its asker in the cast, or the
visit's `reaction` names a beat keyed on it (`content/asker_echo.py`, `check_asker_echoes`). A planted echo and each way a
`reaction` fails are run on the shipped data; the whole shipped data is checked by `load_content`."""
import copy
from collections.abc import Callable, Mapping
from functools import cache
from typing import Any

from gotobeds_app.content.asker_echo import check_asker_echoes
from gotobeds_app.content.callings import callings_from_data
from gotobeds_app.content.forgettings import forgettings_from_data
from gotobeds_app.content.load import CONTENT_KINDS, DATA, OPTIONAL_CONTENT_KINDS, _read, kind_path
from gotobeds_app.content.threadings import threadings_from_data
from gotobeds_app.content.unthreadings import unthreadings_from_data
from gotobeds_app.engine import content_from_data

MOSS = "visits[25].on_outcome.hob_moss_owed"


@cache
def _raw() -> Mapping[str, Any]:
    paths = {kind: kind_path(DATA, kind) for kind in (*CONTENT_KINDS, *OPTIONAL_CONTENT_KINDS)}
    return {kind: _read(path) for kind, path in paths.items() if kind in CONTENT_KINDS or path.exists()}


@cache
def _workings() -> tuple[Any, ...]:
    return (threadings_from_data(_read(DATA / "threadings.json")), unthreadings_from_data(_read(DATA / "unthreadings.json")),
            callings_from_data(_read(DATA / "callings.json")), forgettings_from_data(_read(DATA / "workings" / "forgettings.json")))


def _found(change: Callable[[dict[str, Any]], None] = lambda raw: None) -> list[tuple[str, str]]:
    """The asker-echo findings at the Moss visit, on the shipped data with `change` applied."""
    raw = copy.deepcopy(dict(_raw()))
    change(raw)
    problems = check_asker_echoes(content_from_data(raw), *_workings())
    return [(p.where, p.reason) for p in problems if p.where.startswith("visits[25]")]


def _plant(raw: dict[str, Any]) -> None:
    own = next(s for s in raw["scenes"] if s["id"] == "echo_hob_moss")
    raw["scenes"].append({**own, "id": "echo_hob_moss_called", "when": {"beat": "hob_moss", "is": ["moss_called"]}})


def _reaction(name: str) -> Callable[[dict[str, Any]], None]:
    return lambda raw: next(v for v in raw["visits"] if v["id"] == "hob_moss").update(reaction=name)


def test_an_outcome_with_no_echo_is_flagged() -> None:
    assert _found() == [(MOSS, "no_asker_echo")]


def test_a_planted_echo_with_the_asker_in_its_cast_clears_it() -> None:
    assert _found(_plant) == []


def test_an_echo_without_the_asker_in_its_cast_does_not() -> None:
    def shopkeeper_only(raw: dict[str, Any]) -> None:
        _plant(raw)
        raw["scenes"][-1]["cast"] = []
    assert _found(shopkeeper_only) == [(MOSS, "no_asker_echo")]


def test_a_reaction_keyed_on_the_outcome_stands_in_for_the_echo() -> None:
    assert _found(_reaction("epi_moss_warm")) == []


def test_a_reaction_naming_nothing_is_unknown_and_the_outcome_stays_flagged() -> None:
    assert _found(_reaction("nowhere")) == [("visits[25].reaction", "unknown_id"), (MOSS, "no_asker_echo")]


def test_a_reaction_not_keyed_on_the_outcome_is_refused() -> None:
    assert _found(_reaction("echo_hob_moss")) == [("visits[25].reaction", "reaction_not_keyed")]
