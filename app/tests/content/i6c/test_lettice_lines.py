"""Lettice's lines (#1098): what she says of the dream tea on day 26, the coat on day 33 and the
boy's tea on day 46, each keyed on how that case ended."""
import pytest

from tests.content.i6c.walk import played

DREAM = {"lettice_strong_tea": "echo_strong_tea_said", "lettice_heartsease": "echo_heartsease_said"}
COAT = {"coat_not_held": "echo_coat_not_held_said", "none": "echo_coat_none_said", "coat_dried_burns": "echo_coat_dried_said"}


@pytest.mark.parametrize(("outcome", "line"), DREAM.items())
def test_on_day_26_she_speaks_of_the_tea_she_was_given(outcome: str, line: str) -> None:
    lines = played(26, (("lettice_dream", outcome),))
    assert line in lines and not (set(DREAM.values()) - {line}) & set(lines)


@pytest.mark.parametrize(("outcome", "line"), COAT.items())
def test_on_day_33_she_speaks_of_the_coat_as_it_went(outcome: str, line: str) -> None:
    lines = played(33, (("lettice_coat", outcome),))
    assert line in lines and not (set(COAT.values()) - {line}) & set(lines)


def test_on_day_46_she_pays_first_and_says_what_the_tea_did() -> None:
    lines = played(46, (("lettice_son_walks", "boy_sleep_tea"),))
    assert lines.index("echo_boy_tea_said") == lines.index("echo_lettice_pays_first") + 1
