"""A `when` on a patron's trust (`engine/content/__init__.py`, the scene format; `content/__init__.py`, `check_whens`):
the beat comes only while that patron's trust stands in a band it names; a `when` names a beat or a patron, never both;
and the load checks name a patron that is not one, a band that does not exist, and a visit waiting on a band while
something can still move that patron's trust, which the calendar could not show truly."""
from typing import Any

import pytest

from gotobeds_app.content import check_whens
from gotobeds_app.engine import BOND, ContentFormatError, When, scene_from_data
from tests.trust_contract.build import afternoon_beats, data, world


@pytest.mark.parametrize(("value", "expected"), [
    (BOND, ["s_close"]), (BOND + 2, ["s_close"]), (BOND - 1, []), (0, []), (-1, ["s_low"]),
])
def test_a_beat_comes_only_while_the_patron_stands_in_a_band_its_when_names(value: int, expected: list[str]) -> None:
    assert afternoon_beats(world(), value) == expected


def test_a_when_naming_several_bands_holds_in_any_of_them() -> None:
    d = data()
    d["scenes"][0]["when"]["is"] = ["close", "even"]
    assert afternoon_beats(world(d), 0) == ["s_close"]
    assert afternoon_beats(world(d), -1) == ["s_low"]


def test_a_when_on_trust_parses_with_no_beat() -> None:
    assert scene_from_data(data()["scenes"][0]).when == When(None, ("close",), trust="pat")


def _scene(when: Any) -> dict[str, Any]:
    return {"id": "s", "cast": [], "lines": [], "source": "draft", "when": when}


@pytest.mark.parametrize(("when", "where"), [
    ({"trust": "pat", "beat": "v_pat", "is": ["close"]}, "when"),
    ({"is": ["close"]}, "when"),
    ({"trust": "pat", "is": []}, "when.is"),
    ({"trust": "pat"}, "when.is"),
])
def test_a_when_names_exactly_one_of_a_beat_and_a_patron(when: Any, where: str) -> None:
    with pytest.raises(ContentFormatError) as raised:
        scene_from_data(_scene(when))
    assert raised.value.where == where


def _checked(d: dict[str, Any]) -> list[tuple[str, str]]:
    return [(p.where, p.reason) for p in check_whens(world(d).content, {})]


def _scene_gate(patron: str, bands: list[str]) -> list[tuple[str, str]]:
    d = data()
    d["scenes"][0]["when"] = {"trust": patron, "is": bands}
    return _checked(d)


def test_sound_trust_whens_pass_the_checks() -> None:
    assert _scene_gate("pat", ["close", "even", "wary"]) == []


def test_the_checks_name_a_bad_patron_and_an_unknown_band() -> None:
    assert _scene_gate("reg", ["close"]) == [("scenes[0].when.trust", "not_patron")]
    assert _scene_gate("nobody", ["close"]) == [("scenes[0].when.trust", "unknown_id")]
    assert _scene_gate("pat", ["close", "fond"]) == [("scenes[0].when.is[1]", "unknown_state")]


def test_a_visit_may_not_wait_on_a_band() -> None:
    d = data()
    d["visits"][1]["when"] = {"trust": "pat", "is": ["close", "fond"]}
    assert _checked(d) == [("visits[1].when.is[0]", "unsettled_state"), ("visits[1].when.is[1]", "unknown_state")]


def _late_gate(day: int, crediting: int | None = None) -> list[tuple[str, str]]:
    """`reg`'s visit waits on `pat` being close, placed on `day`; `pat`'s own visit stays on day 1 (due day 3), and with
    `crediting` a third visit on that day credits `pat` with what it meets."""
    d = data()
    d["visits"][1]["when"] = {"trust": "pat", "is": ["close"]}
    d["days"]["played"][0]["morning"] = ["v_pat"]
    d["days"]["played"].append({"day": day, "morning": ["v_reg"], "afternoon": [], "night": [], "source": "draft"})
    if crediting is not None:
        d["visits"].append({**d["visits"][1], "id": "v_cred", "on_outcome": {"o_real": {"meets": "real_problem", "line": "l", "credits": "pat"}}})
        del d["visits"][2]["when"]
        d["days"]["played"].insert(1, {"day": crediting, "morning": ["v_cred"], "afternoon": [], "night": [], "source": "draft"})
    return _checked(d)


def test_a_visit_may_wait_on_a_band_once_nothing_can_move_it_before_the_calendar_shows_it() -> None:
    assert _late_gate(5) == [("visits[1].when.is[0]", "unsettled_state")]
    assert _late_gate(6) == []
    assert _late_gate(9, crediting=5) == [("visits[1].when.is[0]", "unsettled_state")]
    assert _late_gate(9, crediting=4) == []


def _lapse_gate(owes: bool) -> list[tuple[str, str]]:
    """`reg`'s visit waits on `pat` being close, on day 6. `pat`'s visit on day 1 meets nothing whatever is served, so
    concluding moves no trust, and it is due on day 11; with `owes`, a serve can leave a promise that lapses then."""
    d = data()
    d["visits"][1]["when"] = {"trust": "pat", "is": ["close"]}
    d["visits"][0]["due_in_days"] = 10
    replies = d["visits"][0]["on_outcome"]
    for reply in replies.values():
        reply["meets"] = "neither"
    if not owes:
        del replies["o_renew"], replies["o_tea"]
    d["days"]["played"][0]["morning"] = ["v_pat"]
    d["days"]["played"].append({"day": 6, "morning": ["v_reg"], "afternoon": [], "night": [], "source": "draft"})
    return _checked(d)


def test_a_promise_that_can_lapse_after_the_visits_day_keeps_the_band_unsettled() -> None:
    assert _lapse_gate(owes=True) == [("visits[1].when.is[0]", "unsettled_state")]
    assert _lapse_gate(owes=False) == []
