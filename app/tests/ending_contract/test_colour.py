"""How the ending is coloured (`engine/endings/colour.py`) and when every real problem counts as fixed
(`engine/endings/fixed.py`)."""
from dataclasses import replace

from gotobeds_app.engine import LIGHT_MOST, Open, ending, payments
from gotobeds_app.engine.standing.record import KEPT_BROKEN, POOR_BROKEN
from tests.ending_contract.build import ASKED, CURED, on, world, written

W = world()


def _colour(workings: tuple[str, ...], slept: int = 0) -> str:
    reached = ending(on(finished={"a": 1}, workings=workings, slept=slept), W)
    assert reached is not None
    return reached.colouring


def test_little_spent_in_all_is_the_light_version():
    assert _colour(workings=("keeping",) * LIGHT_MOST) == "light"
    assert _colour(workings=("keeping",), slept=LIGHT_MOST - 1) == "light"


def test_otherwise_the_cost_paid_most_often_colours_it():
    assert _colour(workings=("keeping",) * (LIGHT_MOST + 1)) == "years"
    assert _colour(workings=("keeping", "forgetting", "forgetting"), slept=3) == "sleep"
    assert _colour(workings=("keeping", "forgetting", "forgetting", "forgetting"), slept=1) == "memories"


def test_a_tie_goes_to_the_cost_listed_first():
    assert _colour(workings=("keeping", "keeping", "keeping"), slept=3) == "years"
    assert payments(on(workings=("calling_back", "keeping", "forgetting"), slept=2)) == {"years": 2, "sleep": 2, "memories": 1}


def test_the_shops_last_morning_reads_the_counters_record_poor_few_mixed_some_kept_many():
    def shop(right: int, wrong: int, broken: int) -> str:
        state = replace(on(workings=()), diagnosed=(("r_cold", *CURED),) * right + (("a_ill", *ASKED),) * wrong,
                        let_down=(("r_cold", "none", 5),) * broken)
        reached = ending(state, W)
        assert reached is not None and reached.id == "shop"
        return reached.colouring
    assert [shop(3, 1, KEPT_BROKEN), shop(2, 1, 0), shop(3, 1, KEPT_BROKEN + 1), shop(1, 2, 0), shop(4, 0, POOR_BROKEN),
            shop(0, 0, 0)] == ["many", "some", "some", "few", "few", "some"], "a year with no serves is mixed, so some"


def test_a_fate_met_by_a_releasing_counts_and_one_left_does_not():
    base = on(workings=("releasing",), trust={"a": 4}, finished={"a": 1})
    def picked(*results: tuple[str, str]) -> str:
        reached = ending(written(replace(base, results=results)), W)
        assert reached is not None
        return reached.id
    gran = ("r_gran", "gran_free")
    assert picked(("a_ill", "let_out"), gran) == "all_right", "the releasing's case outcome is the result a fate reads"
    assert picked(("a_ill", "none"), gran) == "a_own"
    assert picked(("a_ill", "cured"), gran) == "all_right", "a regular's visit credited to a patron counts"
    assert picked(("a_ill", "cured"), ("r_gran", "none")) == "a_own"
    assert picked(("a_ill", "cured"), gran, ("r_cold", "none")) == "all_right", "a regular's own problem is no patron's fate"
    assert picked(("a_ill", "asked"), gran) == "a_own", "a name the fate leaves out does not meet it"
    pinned = ending(written(replace(base, results=(gran,), ledger=(Open("a_ill", 12),))), W)
    assert pinned is not None and pinned.id == "a_own", "still pinned: not met"
