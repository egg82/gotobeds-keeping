"""tools/work_ab.py judges a tree's counted work against its merge base's: a workload past `RATIO` times the base's
fails by name, one at or under it passes, and less work always passes."""
import work_ab

BASE: dict[str, float] = {"load": 3_309_366, "play": 10_530, "replay": 4_122}


def test_the_load_that_solved_every_releasing_from_scratch_fails_on_load_alone():
    head: dict[str, float] = {"load": 26_965_182, "play": 9_962, "replay": 4_106}
    assert work_ab.over(BASE, head) == ["load"]


def test_a_rise_up_to_the_ratio_passes_and_one_past_it_fails():
    at = {w: v * work_ab.RATIO for w, v in BASE.items()}
    assert work_ab.over(BASE, at) == []
    assert work_ab.over(BASE, {**at, "replay": at["replay"] + 1}) == ["replay"]


def test_less_work_passes():
    assert work_ab.over(BASE, {w: v / 6 for w, v in BASE.items()}) == []
