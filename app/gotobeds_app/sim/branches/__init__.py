"""Every branch is reachable and none softlocks (docs/engineering.md, "Simulator"): `check_branches(library)` plays one
steered run per gated beat and state (or trust band) its `when` names (`check.py`, `trust.py`), and
`check_term_bands(library, world)` one per band a term's `trust` names (`term_bands.py`); the steered player is
`steer.py`."""

from .check import Branch, check_branches, gated
from .names import Named, check_names
from .term_bands import check_term_bands

__all__ = ["Branch", "Named", "check_branches", "check_names", "check_term_bands", "gated"]
