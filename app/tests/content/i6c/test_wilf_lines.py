"""Wilf's lines (#1091): after the day-79 knot his thanks follow how the eels went, and on days 61 and 68 he tells how
the thumb was treated."""
import pytest

from tests.content.i6c.walk import played

THUMB = {"gave_comfrey": "echo_wilf_thumb_comfrey", "gave_goose_fat": "echo_wilf_thumb_goose", "left": "echo_wilf_thumb_left"}
FORGOT = {("wilf_eel_kept", "traded"): "wilf_after_eel_kept", ("wilf_eel_kept", "unmet"): "wilf_after_eel_kept",
          ("wilf_eel_kept", "left"): "wilf_after_eel_kept_left", ("wilf_eel_lost", "traded"): "wilf_after_eel_lost",
          ("wilf_eel_lost", "unmet"): "wilf_after_eel_lost", ("wilf_eel_lost", "left"): "wilf_after_eel_lost_left"}


@pytest.mark.parametrize(("outcome", "line"), THUMB.items())
@pytest.mark.parametrize("day", [61, 68])
def test_he_says_how_the_thumb_was_treated_on_day_61_or_else_on_day_68(outcome: str, line: str, day: int) -> None:
    lines = played(day, (("wilf_hands_festered_thumb", outcome),))
    assert line in lines and not (set(THUMB.values()) - {line}) & set(lines)


def test_the_thumb_is_not_told_twice() -> None:
    seen = (("wilf_hands_festered_thumb", "gave_comfrey"), ("echo_wilf_thumb_comfrey", "seen"))
    assert "echo_wilf_thumb_comfrey" not in played(68, seen)


@pytest.mark.parametrize(("state", "line"), FORGOT.items())
def test_after_the_knot_he_thanks_you_for_the_eels_as_they_went(state: tuple[str, str], line: str) -> None:
    forget, eels = state
    lines = played(89, (("wilf_forget", forget), ("wilf_eels", eels)))
    assert line in lines
    assert not {l for l in FORGOT.values() if l != line} & set(lines)
