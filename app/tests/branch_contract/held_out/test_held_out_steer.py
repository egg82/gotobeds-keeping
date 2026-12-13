"""A run steered to a visit `unmet` holds it out by its own `when` (#1095, #1096): Wat's teaching let go keeps Amos's bell
from day 215, so Kit's burial on day 261 can come with the bell unmet; Maud's years let go keeps the dropsy from day 184,
and the second chance on day 215 releasing her years still brings day 275's changing visit and its angelica echo. The
aims are read from the steers `check_branches` builds, without playing them; `sim --seeds 0` plays them."""
import pytest

from gotobeds_app.content import Library
from gotobeds_app.sim.branches import check
from gotobeds_app.sim.branches.pool import Steer
from gotobeds_app.sim.branches.steering.held_out import held_out
from tests.sim_contract.lib import library

Aims = tuple[tuple[str, str], ...]


def _aims(monkeypatch: pytest.MonkeyPatch, beat: str, state: str) -> Aims:
    built: list[Aims] = []

    def unplayed(_: Library, steers: list[Steer], *__: object) -> list[object]:
        built.extend(s[3] for s in steers)
        return []

    monkeypatch.setattr(check, "play_judged", unplayed)
    check.check_branches(library(), frozenset({beat}), frozenset({state}))
    [aims] = built
    return aims


def _first(aims: Aims) -> dict[str, str]:
    """Each beat's first aim: the one the steered player follows."""
    out: dict[str, str] = {}
    for beat, state in aims:
        out.setdefault(beat, state)
    return out


def test_kit_s_burial_with_the_bell_unmet_lets_wat_s_teaching_go(monkeypatch: pytest.MonkeyPatch) -> None:
    first = _first(_aims(monkeypatch, "echo_kit_easy_end", "unmet"))
    assert (first["wat_teaches_calling"], first["wat_teaches_again"], first["amos_bell"]) == ("left", "wat_teaches", "unmet")


def test_the_angelica_echo_with_the_dropsy_unmet_lets_maud_s_years_go_and_takes_the_second_chance(
        monkeypatch: pytest.MonkeyPatch) -> None:
    first = _first(_aims(monkeypatch, "echo_abner_more_angelica", "unmet"))
    assert (first["abner_maud_years"], first["abner_years_again"], first["abner_maud_changing"]) == (
        "none", "abner_years_again", "abner_more_angelica")


def test_control_a_visit_whose_when_names_its_let_go_state_is_not_held_out() -> None:
    world = library().world()
    assert held_out(world, "wat_teaches_again") == ()
    assert held_out(world, "amos_bell") == (("wat_teaches_calling", "left"), ("wat_teaches_again", "wat_teaches"))
