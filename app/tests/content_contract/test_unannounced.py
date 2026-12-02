"""An unannounced ask visit (`Visit.unannounced`): the calendar never lists it, so its `when` is checked as a scene's
and may wait on a patron's trust or asking; any other visit may not, and an unannounced visit with no `when` is refused
(ruling on #176)."""
from typing import Any

import pytest

from gotobeds_app.content import check_whens
from gotobeds_app.engine import ContentFormatError, World, expected_on, new_game
from tests.content_contract.build import calendar, content, entry
from tests.content_contract.test_ask import with_ask

WHEN = [{"trust": "ann", "is": ["close"]}, {"asked": "ann", "is": ["asked"]}]


def gated(unannounced: bool | None) -> dict[str, Any]:
    d = with_ask()
    visit = entry(d, "visits", "ann_asks")
    visit["when"] = WHEN
    if unannounced is not None:
        visit["unannounced"] = unannounced
    return d


def _checked(d: dict[str, Any]) -> list[tuple[str, str]]:
    return [(p.where, p.reason) for p in check_whens(content(d), {})]


@pytest.mark.parametrize("unannounced", [None, False])
def test_an_announced_visit_may_not_wait_on_trust_or_asking(unannounced: bool | None) -> None:
    assert _checked(gated(unannounced)) == [("visits[2].when[0].is[0]", "unsettled_state"),
                                            ("visits[2].when[1].is[0]", "unsettled_state")]


def test_an_unannounced_visit_waits_on_them_as_a_scene_does() -> None:
    assert _checked(gated(True)) == []
    assert next(v for v in content(gated(True)).visits if v.id == "ann_asks").unannounced


@pytest.mark.parametrize(("when", "found"), [(None, [("visits[2].unannounced", "unannounced_without_when")]),
                                             (WHEN, [])])
def test_an_unannounced_visit_must_wait_on_something(when: Any, found: list[tuple[str, str]]) -> None:
    d = gated(True)
    if when is None:
        del entry(d, "visits", "ann_asks")["when"]
    assert _checked(d) == found


def test_an_unannounced_visit_still_names_real_bands() -> None:
    d = gated(True)
    entry(d, "visits", "ann_asks")["when"] = [{"trust": "ann", "is": ["fond"]}]
    assert _checked(d) == [("visits[2].when.is[0]", "unknown_state")]


def test_only_an_ask_visit_may_be_unannounced() -> None:
    d = with_ask()
    d["visits"][0]["unannounced"] = True
    with pytest.raises(ContentFormatError) as e:
        content(d)
    assert (e.value.where, e.value.reason) == ("visits[0].unannounced", "unknown_field")


@pytest.mark.parametrize(("unannounced", "expected"), [(False, ("ann",)), (True, ())])
def test_the_calendar_never_lists_an_unannounced_visit(unannounced: bool, expected: tuple[str, ...]) -> None:
    d = with_ask()
    entry(d, "visits", "ann_asks")["unannounced"] = unannounced
    world = World(calendar(), content(d), {})
    assert expected_on(new_game(1, world), world, 2) == expected
