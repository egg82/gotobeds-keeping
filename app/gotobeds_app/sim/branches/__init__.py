"""Every branch is reachable and none softlocks (docs/engineering.md, "Simulator"): `check_branches(library)` plays one
steered run per gated beat and state its `when` names, and per scene and band its `trust` names (`check.py`,
`trust.py`); the steered player is `steer.py`."""

from .check import Branch, check_branches, gated
from .trust import trust_gated

__all__ = ["Branch", "check_branches", "gated", "trust_gated"]
