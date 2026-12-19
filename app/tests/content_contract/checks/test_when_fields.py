"""Every kind of condition a `when` can carry survives `When.conditions` and `when_from_data`: the value is built field by
field, so a kind added to one and not the other drops silently."""
from dataclasses import fields

import pytest

from gotobeds_app.engine import When
from gotobeds_app.engine.content.kinds.when_data import CONDITION_KEYS, when_from_data
from gotobeds_app.engine.fields import Fault

SAMPLES: dict[str, str | list[str]] = {
    "beat": "a", "trust": "a", "hold": "a", "asked": "a", "terms": "a", "ending": "a", "door": "a", "fiction": "a",
    "way": "a", "ring": "a", "heavier": ["a", "b"], "fate": "a", "returned": "today", "slept": "today", "clue": "a", "said": "a", "years": "spent",
    "season": "today", "weather": "today", "calendar": "a", "first_case": "a", "made": "any", "pool": "a",
    "lapsed": ["a"], "record": "counter", "rival_trade": "a",
}
"""One value of each condition kind's key, as the data writes it."""


def test_every_condition_kind_has_a_sample_and_a_field() -> None:
    assert set(SAMPLES) == set(CONDITION_KEYS), "a new kind of `when` needs a sample here"
    assert set(CONDITION_KEYS) <= {f.name for f in fields(When)}
    assert {f.name for f in fields(When)} - set(CONDITION_KEYS) == {"states", "also", "within", "job", "ailment"}


def test_a_job_rides_only_on_terms() -> None:
    parsed = when_from_data({"terms": "a", "job": "v", "is": ["x"]}, "when")
    assert (parsed.terms, parsed.job) == ("a", "v")
    assert when_from_data({"terms": "a", "is": ["x"]}, "when").job is None
    with pytest.raises(Fault) as refused:
        when_from_data({"trust": "a", "job": "v", "is": ["x"]}, "when")
    assert (refused.value.where, refused.value.reason) == ("when.job", "conflicting_fields")


@pytest.mark.parametrize("kind", sorted(SAMPLES))
def test_a_condition_keeps_its_kind_through_a_list_and_through_conditions(kind: str) -> None:
    other = "ring" if kind != "ring" else "way"
    window = {"within": [-1, 5]} if kind == "calendar" else {}
    parsed = when_from_data([{kind: SAMPLES[kind], "is": ["x"], **window}, {other: "b", "is": ["y"]}], "when")
    first, second = parsed.conditions
    sample = SAMPLES[kind]
    assert getattr(first, kind) == (tuple(sample) if isinstance(sample, list) else sample)
    assert first.states == ("x",) and first.also == () and first.within == ((-1, 5) if window else None)
    assert getattr(second, other) == "b" and second.states == ("y",)
    assert all(getattr(first, k) is None for k in CONDITION_KEYS if k not in (kind,))
