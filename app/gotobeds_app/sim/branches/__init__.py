"""Every branch is reachable and none softlocks (docs/engineering/simulator.md, "Simulator"): `check_branches(library)`
plays one steered run per gated beat and state (or trust band) its `when` names (`check.py`, `trust.py`), and
`check_term_bands(library, world)` one per band a term's `trust` names (`term_bands.py`); the steered player is
`steer.py`. Every visit and case comes in one of those runs or the names' (`check_reached`, `reached.py`). Every ending and way keeps two routes or more: `check_floor(library)` plays the routes on file
(`routes.py`), each with one visit let go (`floor.py`), the nightly simulator's own job. The shop's introductions come
before what needs them (`check_introductions`, `introduced.py`)."""

from .check import Branch, check_branches, gated
from .floor import Checked, Floor, check_floor
from .introduced import check_introductions
from .names import Named, check_names
from .news.lines import check_held_lines, check_news_lines, said_by
from .reached import check_asked, check_feast_lines, check_reached
from .shop import check_shop
from .term_bands import check_term_bands

__all__ = ["Branch", "Checked", "Floor", "Named", "check_asked", "check_branches", "check_feast_lines", "check_floor", "check_held_lines", "check_introductions", "check_names", "check_news_lines", "check_reached", "check_shop",
           "check_term_bands", "said_by",
           "gated"]
