"""The causeway's posts, counted from the shop outward, which Ebba's figure (`figure.py`) and the hold's `report` reading
(`hold.py`) both name."""

FAR_POST = 7
BACK_STEP = 0
WORKINGS_TO_POST = (1, 2, 3, 5, 6, 7, 8)
"""The workings, counted together, at which she reaches posts 6 down to the back step. The last is the count the
yes-to-every-patron policy ends on; the rest are spaced evenly below it. A placeholder under #64. The simulator keeps
the target true (`sim/story/pace.py`): a player who says yes to every patron reaches the back step around when the
years run out, while one patron's way leaves her partway up the causeway."""
STAYS_AWAY = frozenset({"releasing"})
"""Kinds of working on `State.workings` that never bring her nearer; every other kind does."""
