"""The content format's error, and the `source` every entry carries."""

from collections.abc import Mapping
from typing import Any

from ..fields import at, choice

SOURCES = ("bible", "design", "draft")


class ContentFormatError(ValueError):
    """The data is not content. `where` is the path to the offending part (`visits[1].on_outcome.slept.line`), `reason`
    a code: `missing_field`, `unknown_field`, `bad_type`, `bad_value`, `duplicate_id`, `conflicting_fields`."""

    def __init__(self, where: str, reason: str) -> None:
        super().__init__(f"{where}: {reason}")
        self.where = where
        self.reason = reason


def source(data: Mapping[str, Any], where: str) -> str:
    return choice(data["source"], at(where, "source"), SOURCES)
