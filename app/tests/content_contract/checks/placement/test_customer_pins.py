"""A pinned pool entry (`content/customers/pins.py`): `day` parses as a positive count, and a pin must have its seat, one
pin to a day and the day played with a morning customer."""
import copy

import pytest

from gotobeds_app.engine import ContentFormatError
from tests.content_contract.build import Data, content, line, listing
from tests.content_contract.checks.test_checks_customers import pooled


def two_pinned(first: int, second: int) -> Data:
    """`pooled()` with Ann's cough in the pool beside Bo's, a customer on day 3's morning too, Bo pinned to `first` and Ann
    to `second`."""
    d = pooled()
    ann = copy.deepcopy(d["visits"][-1])
    ann.update(id="ann_cough", villager="ann", request=["ann_cough_ask"], leaves={"missed": "ann_cough_ta"})
    ann["on_outcome"] = {o: {**r, "line": "ann_cough_ta"} for o, r in ann["on_outcome"].items()}
    d["lines"] += [{**line("ann_cough_ask", "ann", None), "spans": next(x for x in d["lines"] if x["id"] == "bo_ask")["spans"]},
                   line("ann_cough_ta", "ann", "Thank you.")]
    d["visits"].append(ann)
    d["customers"]["pool"] += [{"visit": "ann_cough", "source": "draft"}]
    d["days"]["played"].append({"day": 3, "morning": [], "afternoon": [], "night": [], "customers": {"morning": 1}, "source": "design"})
    d["customers"]["pool"][0]["day"], d["customers"]["pool"][1]["day"] = first, second
    return d


def test_pins_on_two_played_days_with_a_morning_customer_are_sound_and_parse() -> None:
    d = two_pinned(2, 3)
    assert listing(d) == []
    pool = content(d).customers
    assert pool is not None and dict(pool.pinned) == {2: "bo_cough", 3: "ann_cough"}


def test_two_pins_on_one_day_are_pin_shared_at_the_second() -> None:
    assert listing(two_pinned(2, 2)) == [("customers.pool[1].day", "pin_shared", ())]


def test_a_pin_on_a_day_not_played_or_with_no_morning_customer_is_pin_unplayed() -> None:
    assert listing(two_pinned(2, 4)) == [("customers.pool[1].day", "pin_unplayed", ())]
    assert listing(two_pinned(1, 3)) == [("customers.pool[0].day", "pin_unplayed", ())], "day 1 brings no customer"


@pytest.mark.parametrize("value", [0, "2", True])
def test_a_pin_that_is_no_positive_day_is_refused_at_its_path(value: object) -> None:
    d = pooled()
    d["customers"]["pool"][0]["day"] = value
    with pytest.raises(ContentFormatError) as e:
        content(d)
    assert "customers.pool[0].day" in str(e.value)
