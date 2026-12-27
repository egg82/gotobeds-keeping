"""The live reading and `survivors`: a mark rules out a condition only by a definite disagreement."""
import random

from gotobeds_app.minigames.diagnosis import Plan, reading, survivors
from tests.diagnosis_contract.gen import SEEDS, clashes_oracle, marks_of, random_case, survivors_oracle


def test_reading_matches_the_documented_rule_on_random_marks() -> None:
    for seed in SEEDS:
        rng = random.Random(seed)
        case = random_case(seed)
        marks = marks_of(case, rng)
        read = reading(case, Plan(marks=marks))
        expected = {c.id: clashes_oracle(case, c.id, marks) for c in case.conditions}
        assert dict(read.ruled_out) == {k: v for k, v in expected.items() if v}
        assert read.surviving == tuple(k for k, v in expected.items() if not v)
        assert read.surviving == survivors(case, marks) == survivors_oracle(case, marks)
