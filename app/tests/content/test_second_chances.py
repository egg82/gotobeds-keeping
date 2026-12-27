"""The check on second chances (`content/offers/second_chance.py`, `check_second_chances`): the shipped content passes, and
each way of breaking one is named."""
from dataclasses import replace

from gotobeds_app.content.offers.second_chance import check_second_chances
from gotobeds_app.services import shipped
from gotobeds_app.engine import When

LIB = shipped()
FIRST, AGAIN = "wat_teaches_calling", "wat_teaches_again"
CONTENT = LIB.content


AGAIN_AT = next(i for i, v in enumerate(CONTENT.visits) if v.id == AGAIN)


def broken(**fields: object) -> list[tuple[str, str]]:
    visits = list(CONTENT.visits)
    visits[AGAIN_AT] = replace(visits[AGAIN_AT], **fields)
    return [(p.where, p.reason) for p in check_second_chances(replace(CONTENT, visits=tuple(visits)))]


def waiting(*states: str) -> When:
    """The shipped `when` with its condition on the first offer naming `states`."""
    again = CONTENT.visits[AGAIN_AT]
    assert again.when is not None
    trust = tuple(c for c in again.when.conditions if c.trust is not None)
    return When("wat_teaches_calling", states, also=trust)


def test_the_shipped_second_chance_passes() -> None:
    assert check_second_chances(CONTENT) == ()


def test_each_way_of_breaking_one_is_named() -> None:
    at = f"visits[{AGAIN_AT}]"
    assert broken(second_chance_of="nobody") == [(f"{at}.second_chance_of", "unknown_id")]
    assert (f"{at}.second_chance_of", "not_a_second_chance") in broken(second_chance_of="bryony_keep_gran")
    assert (at, "second_chance_too_soon") in broken(second_chance_of="wat_kit_cough")
    assert broken(unannounced=False) == [(f"{at}.unannounced", "second_chance_unannounced")]
    assert broken(when=waiting("unmet", "left", "owed")) == [(f"{at}.when", "second_chance_when")]
    assert broken(when=waiting()) == [(f"{at}.when", "second_chance_when")]
