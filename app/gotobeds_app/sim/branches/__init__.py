"""Every branch is reachable and none softlocks (docs/engineering.md, "Simulator"): `check_branches(library)` plays one
steered run per gated beat and state (or trust band) its `when` names (`check.py`, `trust.py`); the steered player is
`steer.py`."""

from .check import Branch, check_branches, gated
from .names import Named, check_names

__all__ = ["Branch", "Named", "check_branches", "check_names", "gated"]
