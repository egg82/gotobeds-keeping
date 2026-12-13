"""A pinned visit says no `first_case` news line (`engine/counter/news.py`): the line waits for the villager's next
ordinary visit. Seed 1's diligent run serves Amos right on day 1, brings his pinned chilblains on day 4 and his next
ordinary visit on day 12."""
import pytest

from gotobeds_app.sim import play
from tests.sim_contract.lib import library

SEED, PLAYER, PIN_DAY, NEXT_DAY = 1, "diligent", 4, 12
LINE = "amos_first_case_winter_right"


@pytest.mark.xfail(strict=True, reason="#1079: the pinned visit says the first_case line")
def test_amos_first_case_line_waits_for_his_next_ordinary_visit() -> None:
    run = play(library(), SEED, PLAYER, NEXT_DAY + 1, checked=False)
    came = {line: day for key, line, day in run.state.said if line.startswith("amos_hands_chilblains") or line == LINE}
    assert came.get("amos_hands_chilblains") == PIN_DAY, "the pin came on its day"
    assert came.get(LINE) == NEXT_DAY
