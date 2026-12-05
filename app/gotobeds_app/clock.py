"""The one injectable clock (docs/engineering/writing-code.md, "Rules from day one"): wall time for records such as when
a save was made, never game time, which is the save's own. Nothing calls `datetime.now()` or SQL `now()`; a test passes
a fixed or stepped clock."""

from collections.abc import Callable
from datetime import datetime, timezone

type Clock = Callable[[], datetime]
"""Returns an aware UTC datetime."""


def system() -> datetime:
    return datetime.now(timezone.utc)
