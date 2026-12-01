"""A scene's `trust` (`engine/content/__init__.py`, the scene format; `content/__init__.py`, `check_whens`): the scene
comes only while the patron's trust stands in a band it names; only a scene may carry one; and the load checks name a
patron that is not one, or a band that does not exist."""
from typing import Any

import pytest

from gotobeds_app.content import check_whens
from gotobeds_app.engine import BOND, ContentFormatError, TrustWhen, scene_from_data, visit_from_data
from tests.trust_contract.build import afternoon_beats, data, world


@pytest.mark.parametrize(("value", "expected"), [
    (BOND, ["s_close"]), (BOND + 2, ["s_close"]), (BOND - 1, []), (0, []), (-1, ["s_low"]),
])
def test_a_scene_comes_only_while_the_patron_stands_in_a_band_it_names(value: int, expected: list[str]) -> None:
    assert afternoon_beats(world(), value) == expected


def test_a_scene_naming_several_bands_comes_in_any_of_them() -> None:
    d = data()
    d["scenes"][0]["trust"]["is"] = ["close", "even"]
    assert afternoon_beats(world(d), 0) == ["s_close"]
    assert afternoon_beats(world(d), -1) == ["s_low"]


def test_the_trust_field_parses_into_its_gate() -> None:
    scene = scene_from_data(data()["scenes"][0])
    assert scene.trust == TrustWhen("pat", ("close",)) and scene.when is None
    assert scene_from_data({"id": "s", "cast": [], "lines": [], "source": "draft"}).trust is None


@pytest.mark.parametrize("trust", [{"patron": "pat"}, {"patron": "pat", "is": []}, {"is": ["close"]}, "close"])
def test_a_malformed_trust_is_refused(trust: Any) -> None:
    with pytest.raises(ContentFormatError) as raised:
        scene_from_data({"id": "s", "cast": [], "lines": [], "source": "draft", "trust": trust})
    assert raised.value.where.startswith("trust")


def test_a_visit_cannot_carry_a_trust() -> None:
    visit = data()["visits"][0] | {"trust": {"patron": "pat", "is": ["close"]}}
    with pytest.raises(ContentFormatError):
        visit_from_data(visit)


def _checked(patron: str, bands: list[str]) -> list[tuple[str, str]]:
    d = data()
    d["scenes"][0]["trust"] = {"patron": patron, "is": bands}
    return [(p.where, p.reason) for p in check_whens(world(d).content, {})]


def test_sound_trust_gates_pass_the_checks() -> None:
    assert _checked("pat", ["close", "even", "wary"]) == []


def test_the_checks_name_a_bad_patron_and_an_unknown_band() -> None:
    assert _checked("reg", ["close"]) == [("scenes[0].trust.patron", "not_patron")]
    assert _checked("nobody", ["close"]) == [("scenes[0].trust.patron", "unknown_id")]
    assert _checked("pat", ["close", "fond"]) == [("scenes[0].trust.is[1]", "unknown_state")]
