"""A story answer is free unless its reply carries `hours`, the shop's own time spent (docs/decisions/counter.md,
"The front room's ordinary customers"): Lettice's two dry-and-burn answers take an hour; every other coat answer is free. A reply's `hours` is a positive
whole number, only on a reply that concludes at once, and never on a pool visit, whose every serve already takes `SERVE_HOURS`."""
from dataclasses import replace
from typing import Any

import pytest

from gotobeds_app import engine
from gotobeds_app.api.counter_views import counter_view
from gotobeds_app.engine import ContentFormatError
from tests.content.test_lettice import WORLD, coat_after
from tests.content_contract.build import content, data, entry, listing
from tests.content_contract.checks.test_checks_customers import pooled

CONFESSED = engine.Serve("lettice_dream", "guilt", "ask_door")
COSTED = (("lettice_coat", "damp", "dry_burn", CONFESSED), ("lettice_coat_held", "damp", "dry_burn", None))


@pytest.mark.parametrize(("beat", "condition", "remedy", "first"), COSTED)
def test_drying_the_coat_to_burn_it_takes_an_hour(beat: str, condition: str, remedy: str, first: engine.Serve | None) -> None:
    state = coat_after(first)
    after = engine.apply(state, engine.Serve(beat, condition, remedy), WORLD)
    assert state.hours_left - after.hours_left == 1


@pytest.mark.parametrize(("beat", "condition", "remedy", "first"), COSTED)
def test_the_shop_refuses_the_dry_and_burn_with_no_hour_left(beat: str, condition: str, remedy: str, first: engine.Serve | None) -> None:
    state = replace(coat_after(first), hours_left=0)
    with pytest.raises(engine.Refused) as refused:
        engine.apply(state, engine.Serve(beat, condition, remedy), WORLD)
    assert refused.value.reason == "not_enough_hours"


def test_the_other_coat_answers_stay_free() -> None:
    state = coat_after(CONFESSED)
    after = engine.apply(state, engine.Serve("lettice_coat", "held", "tell_held"), WORLD)
    assert after.hours_left == state.hours_left


@pytest.mark.parametrize(("beat", "first"), (("lettice_coat", CONFESSED), ("lettice_coat_held", None)))
def test_the_case_says_before_the_commit_which_remedy_takes_the_hour(beat: str, first: engine.Serve | None) -> None:
    card = counter_view(coat_after(first), WORLD)
    assert card is not None and card.beat == beat and card.serve_hours == 0
    assert {f.remedy: (f.kind, f.hours) for f in card.remedy_from} == {"dry_burn": ("story", 1)}


def with_hours(**reply: Any) -> dict[str, Any]:
    d = data()
    entry(d, "visits", "ann_visit")["on_outcome"]["o_tonic"] |= reply
    return d


def test_a_reply_with_hours_parses_to_them_and_one_without_is_free() -> None:
    visit = next(v for v in content(with_hours(hours=2)).visits if v.id == "ann_visit")
    assert (visit.on_outcome["o_tonic"].hours, visit.on_outcome["o_tea"].hours) == (2, 0)


@pytest.mark.parametrize(("value", "reason"), [(0, "bad_value"), (-1, "bad_value"), (1.5, "bad_type"), (True, "bad_type"), ("1", "bad_type")])
def test_hours_must_be_a_positive_whole_number(value: Any, reason: str) -> None:
    with pytest.raises(ContentFormatError) as e:
        content(with_hours(hours=value))
    assert (e.value.where, e.value.reason) == ("visits[0].on_outcome.o_tonic.hours", reason)


@pytest.mark.parametrize("other", [{"hands_over": "balm"}, {"concludes": True}])
def test_hours_is_refused_beside_a_reply_that_owes_work_or_picks(other: dict[str, Any]) -> None:
    with pytest.raises(ContentFormatError) as e:
        content(with_hours(hours=1, **other))
    assert (e.value.where, e.value.reason) == ("visits[0].on_outcome.o_tonic.hours", "unknown_field")


def test_a_pool_visit_may_not_carry_hours() -> None:
    d = pooled()
    assert ("customers.pool[0].visit", "not_plain", ()) not in listing(d)
    d["visits"][-1]["on_outcome"]["o_tonic"]["hours"] = 1
    assert ("customers.pool[0].visit", "not_plain", ()) in listing(d)
