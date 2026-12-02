"""The two authored fields for the player: a recipe's `author` and a span's `you`."""
import pytest

from tests.content_contract.build import GONE, content, data, put
from tests.content_contract.test_format import refused
from tests.content_contract.test_recipes import with_recipe

RECIPE = ("recipes", 0)
SPAN = ("lines", 0, "spans", 0)


def test_author_and_you_load_and_author_defaults_to_ebba() -> None:
    c = content(put(put(with_recipe(), (*RECIPE, "author"), "you"), (*SPAN, "you"), "address"))
    assert c.recipes[0].author == "you"
    assert content(with_recipe()).recipes[0].author == "ebba"
    assert (c.lines[0].spans[0].you, c.lines[0].spans[1].you) == ("address", None)


@pytest.mark.parametrize("kind", ["address", "subject", "object", "possessive"])
def test_every_kind_of_you_is_accepted(kind: str) -> None:
    assert content(put(data(), (*SPAN, "you"), kind)).lines[0].spans[0].you == kind


@pytest.mark.parametrize(("path", "value", "where", "reason"), [
    ((*RECIPE, "author"), "me", "recipes[0].author", "bad_value"),
    ((*RECIPE, "author"), 1, "recipes[0].author", "bad_type"),
    ((*SPAN, "you"), "name", "lines[0].spans[0].you", "bad_value"),
    ((*SPAN, "you"), 3, "lines[0].spans[0].you", "bad_type"),
])
def test_a_bad_field_is_refused_at_its_path(path: tuple[str | int, ...], value: object, where: str, reason: str) -> None:
    error = refused(put(with_recipe(), path, value))
    assert (error.where, error.reason) == (where, reason)


def test_the_fallback_text_is_required_beside_you() -> None:
    error = refused(put(put(data(), (*SPAN, "you"), "address"), (*SPAN, "text"), GONE))
    assert (error.where, error.reason) == ("lines[0].spans[0].text", "missing_field")
