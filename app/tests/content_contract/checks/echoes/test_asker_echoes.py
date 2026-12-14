"""Every outcome an ask visit records for night work its asker was promised (a threading, releasing, calling back or forgetting) has
an `echo: true` scene keyed on it, or the visit's `reaction` names a beat keyed on it (`content/offers/asker_echo.py`,
`check_asker_echoes`). Each case is run on the shipped data with one change; `load_content` checks the whole data."""
import copy
import json
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import Any

import pytest

from gotobeds_app.content.offers.asker_echo import check_asker_echoes
from gotobeds_app.content.callings import callings_from_data
from gotobeds_app.content.forgettings import forgettings_from_data
from gotobeds_app.content.load import CONTENT_KINDS, DATA, OPTIONAL_CONTENT_KINDS, kind_path
from gotobeds_app.content.threadings import threadings_from_data
from gotobeds_app.content.unthreadings import unthreadings_from_data
from gotobeds_app.engine import content_from_data

def _json(path: Path) -> Any:
    return json.loads(path.read_text())


Change = Callable[[dict[str, Any]], None]


@pytest.fixture(scope="module")
def shipped_data() -> tuple[Mapping[str, Any], tuple[Any, ...]]:
    paths = {kind: kind_path(DATA, kind) for kind in (*CONTENT_KINDS, *OPTIONAL_CONTENT_KINDS)}
    raw = {kind: _json(path) for kind, path in paths.items() if kind in CONTENT_KINDS or path.exists()}
    workings = (threadings_from_data(_json(DATA / "threadings.json")), unthreadings_from_data(_json(DATA / "unthreadings.json")),
                callings_from_data(_json(DATA / "callings.json")), forgettings_from_data(_json(DATA / "workings" / "forgettings.json")))
    return raw, workings


@pytest.fixture
def found(shipped_data: tuple[Mapping[str, Any], tuple[Any, ...]]) -> Callable[..., list[tuple[str, str]]]:
    """The asker-echo findings (where, reason) on the shipped data with `change` applied."""
    raw, workings = shipped_data

    def run(change: Change = lambda data: None) -> list[tuple[str, str]]:
        data = copy.deepcopy(dict(raw))
        change(data)
        return [(p.where, p.reason) for p in check_asker_echoes(content_from_data(data), *workings)]
    return run


def _visit(data: dict[str, Any], visit_id: str) -> dict[str, Any]:
    return next(v for v in data["visits"] if v["id"] == visit_id)


def _drop_scene(*scene_ids: str) -> Change:
    def change(data: dict[str, Any]) -> None:
        for i in scene_ids:
            data["scenes"].remove(next(s for s in data["scenes"] if s["id"] == i))
    return change


def _reaction(visit_id: str, outcome: str, name: str | None) -> Change:
    def change(data: dict[str, Any]) -> None:
        visit = _visit(data, visit_id)
        kept: dict[str, list[str]] = {k: v for k, v in visit.get("reaction", {}).items() if k != outcome}
        visit["reaction"] = kept | ({outcome: [name]} if name else {})
    return change


MOSS = "visits[25].on_outcome.hob_moss_owed"
BURN = "visits[36].on_outcome.wilf_forget_owed"


def test_the_shipped_data_has_no_outcome_without_its_echo_or_reaction(found: Callable[..., list[tuple[str, str]]]) -> None:
    assert found() == []


def test_an_outcome_with_its_castless_echo_removed_is_flagged(found: Callable[..., list[tuple[str, str]]]) -> None:
    assert found(_drop_scene("echo_hob_moss_called")) == [(MOSS, "no_asker_echo")]


def test_an_echo_on_the_other_route_of_a_second_chance_does_not_cover_the_second(found: Callable[..., list[tuple[str, str]]]) -> None:
    assert [w for w, _ in found(_drop_scene("echo_browband_called_again"))] == ["visits[24].on_outcome.wat_teaches"]


def test_a_forgetting_outcome_is_covered_by_its_named_scene_only(found: Callable[..., list[tuple[str, str]]]) -> None:
    assert found(_reaction("wilf_forget", "wilf_eel_lost", None)) == [(BURN, "no_asker_echo")]


def test_a_reaction_naming_nothing_is_unknown(found: Callable[..., list[tuple[str, str]]]) -> None:
    assert found(_reaction("wilf_forget", "wilf_eel_lost", "nowhere")) == [("visits[36].reaction.wilf_eel_lost", "unknown_id")]


def test_a_reaction_not_keyed_on_its_outcome_is_refused(found: Callable[..., list[tuple[str, str]]]) -> None:
    assert found(_reaction("wilf_forget", "wilf_eel_lost", "wilf_forgot_kept")) == [("visits[36].reaction.wilf_eel_lost", "reaction_not_keyed")]


def _rekey_scene(scene_id: str, beat: str) -> Change:
    def change(data: dict[str, Any]) -> None:
        scene = next(s for s in data["scenes"] if s["id"] == scene_id)
        for c in scene["when"] if isinstance(scene["when"], list) else [scene["when"]]:
            if c.get("beat") == "bryony_asks_seventeen":
                c["beat"] = beat
    return change


def test_every_scene_a_reaction_names_is_validated(found: Callable[..., list[tuple[str, str]]]) -> None:
    assert found(_rekey_scene("bryony_seventeen_sundew", "lettice_forget")) == [("visits[14].reaction.bryony_kept", "reaction_not_keyed")]


def test_a_forgetting_with_its_castless_echo_removed_is_flagged(found: Callable[..., list[tuple[str, str]]]) -> None:
    assert found(_drop_scene("echo_ribbon_gone", "echo_coat_rail_gone")) == [("visits[34].on_outcome.lettice_forget_owed", "no_asker_echo")]


def test_a_daylight_errand_with_no_echo_is_not_held(found: Callable[..., list[tuple[str, str]]], shipped_data: Any) -> None:
    raw, _ = shipped_data
    errand = _visit(dict(raw), "wilf_bottle")
    assert errand["on_outcome"]["wilf_step_made"]["meets"] == "request" and not any(
        s.get("when", {}).get("beat") == "wilf_bottle" for s in raw["scenes"] if isinstance(s.get("when"), dict) and s.get("echo"))
    assert found() == []


def _scene(data: dict[str, Any], scene_id: str) -> dict[str, Any]:
    return next(s for s in data["scenes"] if s["id"] == scene_id)


def _recast(scene_id: str, cast: list[str], echo: bool) -> Change:
    def change(data: dict[str, Any]) -> None:
        scene = _scene(data, scene_id)
        scene["cast"], scene["echo"] = cast, echo
        if not echo:
            del scene["echo"]
    return change


RENEWAL, RENEWAL_ECHO = "wat_kit_renewal", "echo_wat_kit_renewal_lapsed"


def _lapse_fault(data: Mapping[str, Any]) -> tuple[str, str]:
    index = next(i for i, v in enumerate(data["visits"]) if v["id"] == RENEWAL)
    return f"visits[{index}].on_outcome.wat_renew", "no_lapse_echo"


def test_a_promise_that_can_lapse_with_its_lapse_echo_removed_is_flagged(found: Callable[..., list[tuple[str, str]]], shipped_data: Any) -> None:
    assert found(_drop_scene(RENEWAL_ECHO)) == [_lapse_fault(shipped_data[0])]


def test_a_scene_reading_the_lapse_without_the_asker_in_its_cast_does_not_cover_it(found: Callable[..., list[tuple[str, str]]], shipped_data: Any) -> None:
    assert found(_recast(RENEWAL_ECHO, ["ivy"], False)) == [_lapse_fault(shipped_data[0])]


def test_an_echo_scene_with_no_cast_covers_the_lapse(found: Callable[..., list[tuple[str, str]]]) -> None:
    assert found(_recast(RENEWAL_ECHO, [], True)) == []


def test_a_scene_with_the_asker_in_its_cast_covers_the_lapse_without_being_an_echo(found: Callable[..., list[tuple[str, str]]]) -> None:
    assert found(_recast(RENEWAL_ECHO, ["wat"], False)) == []


def test_an_epilogue_reading_the_beat_standing_none_does_not_cover_it(found: Callable[..., list[tuple[str, str]]], shipped_data: Any) -> None:
    def change(data: dict[str, Any]) -> None:
        scene = _scene(data, RENEWAL_ECHO)
        scene["cast"], scene["when"] = ["wat"], [{"fiction": "you_stayed", "is": ["light"]}, {"beat": RENEWAL, "is": ["none"]}]
        scene.pop("echo", None)
    assert found(change) == [_lapse_fault(shipped_data[0])]


def test_a_diagnosis_standing_none_does_not_read_its_lapse_since_one_never_served_stands_so_too(
        found: Callable[..., list[tuple[str, str]]], shipped_data: Any) -> None:
    def change(data: dict[str, Any]) -> None:
        _scene(data, "echo_wat_kit_renewal_lapsed")["when"] = {"beat": RENEWAL, "is": ["none"]}
    assert found(change) == [_lapse_fault(shipped_data[0])]
